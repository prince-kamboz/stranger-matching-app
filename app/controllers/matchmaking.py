import asyncio
import json
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import timedelta, datetime, timezone
from typing import Optional

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy.orm import Session

from livekit import api
from app.deps import get_current_user, get_db
from app.models import ConnectionEvent, ConnectionLog, MatchParticipant, MatchSession, User, UserProfile

load_dotenv()

LIVEKIT_URL = os.getenv("LIVEKIT_URL")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

if not LIVEKIT_API_KEY or not LIVEKIT_API_SECRET:
    raise RuntimeError("LIVEKIT_API_KEY and LIVEKIT_API_SECRET must be set")

WAITING_TTL_SECONDS = 300
MATCH_TTL_SECONDS = 900
WAITING_QUEUE_KEY = "waiting_queue"
WAITING_ITEM_PREFIX = "waiting:"

router = APIRouter(prefix="/match", tags=["matchmaking"])
lock = asyncio.Lock()
redis: Optional[Redis] = None


@dataclass
class WaitingUser:
    ticket: str
    user_id: str
    name: str
    created_at: float


@dataclass
class Participant:
    ticket: str
    user_id: str
    name: str
    token: str
    delivered: bool = False


@dataclass
class Session:
    session_id: str
    room: str
    created_at: float
    participants: dict[str, Participant] = field(default_factory=dict)


class JoinRequest(BaseModel):
    user_id: Optional[str] = Field(default=None, description="Client-provided user id")
    name: Optional[str] = Field(default=None, description="Display name")


class JoinResponse(BaseModel):
    status: str
    ticket: Optional[str] = None
    session_id: Optional[str] = None
    room: Optional[str] = None
    token: Optional[str] = None
    peer_user_id: Optional[str] = None
    peer_name: Optional[str] = None
    livekit_url: Optional[str] = None


class PollResponse(BaseModel):
    status: str
    ticket: Optional[str] = None
    session_id: Optional[str] = None
    room: Optional[str] = None
    token: Optional[str] = None
    peer_user_id: Optional[str] = None
    peer_name: Optional[str] = None
    livekit_url: Optional[str] = None


class LeaveRequest(BaseModel):
    ticket: str


def _now() -> float:
    return time.time()


def _session_key(session_id: str) -> str:
    return f"session:{session_id}"


def _ticket_key(ticket: str) -> str:
    return f"ticket:{ticket}"


def _waiting_key(ticket: str) -> str:
    return f"{WAITING_ITEM_PREFIX}{ticket}"


def _parse_waiting(raw: Optional[str]) -> Optional[WaitingUser]:
    if not raw:
        return None
    try:
        payload = json.loads(raw)
        return WaitingUser(**payload)
    except Exception:
        return None


def _parse_session(raw: Optional[str]) -> Optional[Session]:
    if not raw:
        return None
    try:
        payload = json.loads(raw)
        participants = {
            ticket: Participant(**participant)
            for ticket, participant in payload.get("participants", {}).items()
        }
        return Session(
            session_id=payload["session_id"],
            room=payload["room"],
            created_at=payload["created_at"],
            participants=participants,
        )
    except Exception:
        return None


def _session_payload(session: Session) -> dict:
    return {
        "session_id": session.session_id,
        "room": session.room,
        "created_at": session.created_at,
        "participants": {
            ticket: asdict(participant)
            for ticket, participant in session.participants.items()
        },
    }


def _make_token(identity: str, name: str, room: str) -> str:
    token = (
        api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        .with_identity(identity)
        .with_name(name)
        .with_ttl(timedelta(hours=1))
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room,
                can_publish=True,
                can_publish_data=True,
                can_subscribe=True,
            )
        )
        .to_jwt()
    )
    return token


def _livekit_api_url() -> Optional[str]:
    if not LIVEKIT_URL:
        return None
    if LIVEKIT_URL.startswith("wss://"):
        return "https://" + LIVEKIT_URL[len("wss://"):]
    if LIVEKIT_URL.startswith("ws://"):
        return "http://" + LIVEKIT_URL[len("ws://"):]
    return LIVEKIT_URL


async def _ensure_room(room: str) -> None:
    api_url = _livekit_api_url()
    if not api_url:
        return
    try:
        async with api.LiveKitAPI(
            url=api_url,
            api_key=LIVEKIT_API_KEY,
            api_secret=LIVEKIT_API_SECRET,
        ) as lkapi:
            await lkapi.room.create_room(api.CreateRoomRequest(name=room))
    except Exception:
        return


async def _remove_participant(room: str, identity: str) -> None:
    api_url = _livekit_api_url()
    if not api_url:
        return
    try:
        async with api.LiveKitAPI(
            url=api_url,
            api_key=LIVEKIT_API_KEY,
            api_secret=LIVEKIT_API_SECRET,
        ) as lkapi:
            await lkapi.room.remove_participant(
                api.RoomParticipantIdentity(room=room, identity=identity)
            )
    except Exception:
        return


async def _delete_room(room: str) -> None:
    api_url = _livekit_api_url()
    if not api_url:
        return
    try:
        async with api.LiveKitAPI(
            url=api_url,
            api_key=LIVEKIT_API_KEY,
            api_secret=LIVEKIT_API_SECRET,
        ) as lkapi:
            await lkapi.room.delete_room(api.DeleteRoomRequest(room=room))
    except Exception:
        return


async def startup() -> None:
    global redis
    redis = Redis.from_url(REDIS_URL, decode_responses=True)
    await redis.ping()


async def shutdown() -> None:
    if redis:
        await redis.close()


@router.post("/join", response_model=JoinResponse)
async def join(
    req: JoinRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JoinResponse:
    user_id = str(user.id)
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    name = profile.display_name if profile and profile.display_name else "Guest"
    if req.name:
        name = req.name.strip() or name

    ticket = uuid.uuid4().hex

    async with lock:
        assert redis is not None
        first = None
        while True:
            other_ticket = await redis.lpop(WAITING_QUEUE_KEY)
            if not other_ticket:
                break
            raw_waiting = await redis.get(_waiting_key(other_ticket))
            waiting = _parse_waiting(raw_waiting)
            if waiting:
                first = waiting
                await redis.delete(_waiting_key(other_ticket))
                break

        if first is None:
            waiting = WaitingUser(
                ticket=ticket,
                user_id=user_id,
                name=name,
                created_at=_now(),
            )
            await redis.set(
                _waiting_key(ticket),
                json.dumps(asdict(waiting)),
                ex=WAITING_TTL_SECONDS,
            )
            await redis.rpush(WAITING_QUEUE_KEY, ticket)
            return JoinResponse(
                status="waiting",
                ticket=ticket,
                livekit_url=LIVEKIT_URL,
            )

        session_id = f"session-{uuid.uuid4().hex[:12]}"
        room = f"room-{uuid.uuid4().hex[:12]}"
        first_token = _make_token(first.user_id, first.name, room)
        second_token = _make_token(user_id, name, room)

        session = Session(session_id=session_id, room=room, created_at=_now())
        session.participants[first.ticket] = Participant(
            ticket=first.ticket,
            user_id=first.user_id,
            name=first.name,
            token=first_token,
            delivered=False,
        )
        session.participants[ticket] = Participant(
            ticket=ticket,
            user_id=user_id,
            name=name,
            token=second_token,
            delivered=True,
        )
        session_payload = _session_payload(session)
        await redis.set(
            _session_key(session_id),
            json.dumps(session_payload),
            ex=MATCH_TTL_SECONDS,
        )
        await redis.set(_ticket_key(first.ticket), session_id, ex=MATCH_TTL_SECONDS)
        await redis.set(_ticket_key(ticket), session_id, ex=MATCH_TTL_SECONDS)

    await _ensure_room(room)

    match_session = MatchSession(room_name=room)
    db.add(match_session)
    db.flush()

    db.add(MatchParticipant(match_session_id=match_session.id, user_id=first.user_id))
    db.add(MatchParticipant(match_session_id=match_session.id, user_id=user_id))

    db.add(ConnectionLog(
        match_session_id=match_session.id,
        user_a_id=first.user_id,
        user_b_id=user_id,
    ))

    db.add(ConnectionEvent(
        match_session_id=match_session.id,
        user_id=user_id,
        event_type="matched",
        payload={"peer_id": first.user_id},
    ))

    db.commit()

    return JoinResponse(
        status="matched",
        ticket=ticket,
        session_id=session_id,
        room=room,
        token=second_token,
        peer_user_id=first.user_id,
        peer_name=first.name,
        livekit_url=LIVEKIT_URL,
    )


@router.get("/poll/{ticket}", response_model=PollResponse)
async def poll(ticket: str, db: Session = Depends(get_db)) -> PollResponse:
    async with lock:
        assert redis is not None
        session_id = await redis.get(_ticket_key(ticket))
        if session_id:
            raw_session = await redis.get(_session_key(session_id))
            session = _parse_session(raw_session)
            participant = session.participants.get(ticket) if session else None
            if session and participant and not participant.delivered:
                participant.delivered = True
                peer = next(
                    p for p in session.participants.values() if p.ticket != ticket
                )
                await redis.set(
                    _session_key(session.session_id),
                    json.dumps(_session_payload(session)),
                    ex=MATCH_TTL_SECONDS,
                )
                return PollResponse(
                    status="matched",
                    ticket=ticket,
                    session_id=session.session_id,
                    room=session.room,
                    token=participant.token,
                    peer_user_id=peer.user_id,
                    peer_name=peer.name,
                    livekit_url=LIVEKIT_URL,
                )

        raw_waiting = await redis.get(_waiting_key(ticket))
        waiting = _parse_waiting(raw_waiting)
        if waiting:
            return PollResponse(
                status="waiting",
                ticket=ticket,
                livekit_url=LIVEKIT_URL,
            )

        raise HTTPException(status_code=404, detail="ticket not found or expired")


@router.post("/leave")
async def leave(req: LeaveRequest, db: Session = Depends(get_db)) -> dict:
    session_to_cleanup: Optional[Session] = None
    identity_to_remove: Optional[str] = None
    room_to_delete: Optional[str] = None

    async with lock:
        assert redis is not None
        raw_waiting = await redis.get(_waiting_key(req.ticket))
        waiting = _parse_waiting(raw_waiting)
        if waiting:
            await redis.delete(_waiting_key(req.ticket))
            await redis.lrem(WAITING_QUEUE_KEY, 0, req.ticket)
            return {"status": "left"}

        session_id = await redis.get(_ticket_key(req.ticket))
        if not session_id:
            raise HTTPException(status_code=404, detail="ticket not found")

        raw_session = await redis.get(_session_key(session_id))
        session = _parse_session(raw_session)
        if not session:
            raise HTTPException(status_code=404, detail="session not found")

        participant = session.participants.pop(req.ticket, None)
        if not participant:
            raise HTTPException(status_code=404, detail="participant not found")

        identity_to_remove = participant.user_id
        await redis.delete(_ticket_key(req.ticket))
        if not session.participants:
            await redis.delete(_session_key(session_id))
            room_to_delete = session.room
        else:
            session_to_cleanup = session
            await redis.set(
                _session_key(session.session_id),
                json.dumps(_session_payload(session)),
                ex=MATCH_TTL_SECONDS,
            )

    if identity_to_remove and session_to_cleanup:
        await _remove_participant(session_to_cleanup.room, identity_to_remove)

    if room_to_delete:
        await _delete_room(room_to_delete)

        match = db.query(MatchSession).filter(MatchSession.room_name == room_to_delete).first()
        if match:
            match.status = "ended"
            match.ended_at = datetime.now(timezone.utc)
            log = db.query(ConnectionLog).filter(
                ConnectionLog.match_session_id == match.id,
                ConnectionLog.ended_at.is_(None),
            ).order_by(ConnectionLog.started_at.desc()).first()
            if log:
                log.ended_at = match.ended_at
                log.duration_seconds = int((log.ended_at - log.started_at).total_seconds())
            db.commit()

    return {"status": "left"}
