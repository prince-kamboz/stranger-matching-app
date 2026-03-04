from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
import uuid

from app.deps import get_current_user, get_db
from app.models import FriendRequest, Friendship, User, UserProfile

router = APIRouter(prefix="/friends", tags=["friends"])


class FriendRequestCreate(BaseModel):
    recipient: str  # can be user_id (uuid) or @user_name


class FriendRequestResponse(BaseModel):
    id: str
    requester_id: str
    recipient_id: str
    status: str


class FriendResponse(BaseModel):
    user_id: str


def _resolve_recipient(db: Session, recipient: str) -> User | None:
    value = recipient.strip()
    if value.startswith("@"):
        value = value[1:]
    # Try username lookup first
    profile = db.query(UserProfile).filter(UserProfile.user_name == value).first()
    if profile:
        return db.query(User).filter(User.id == profile.user_id).first()
    # Fallback: try as user id only if it's a valid UUID
    try:
        uuid.UUID(value)
    except ValueError:
        return None
    return db.query(User).filter(User.id == value).first()


@router.post("/requests", response_model=FriendRequestResponse)
def send_request(
    payload: FriendRequestCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FriendRequestResponse:
    recipient_user = _resolve_recipient(db, payload.recipient)
    if not recipient_user:
        raise HTTPException(status_code=404, detail="recipient not found")

    if recipient_user.id == user.id:
        raise HTTPException(status_code=400, detail="cannot friend yourself")

    existing = db.query(FriendRequest).filter(
        FriendRequest.requester_id == user.id,
        FriendRequest.recipient_id == recipient_user.id,
    ).first()
    if existing:
        return FriendRequestResponse(
            id=str(existing.id),
            requester_id=str(existing.requester_id),
            recipient_id=str(existing.recipient_id),
            status=existing.status,
        )

    fr = FriendRequest(
        requester_id=user.id,
        recipient_id=recipient_user.id,
    )
    db.add(fr)
    db.commit()
    db.refresh(fr)
    return FriendRequestResponse(
        id=str(fr.id),
        requester_id=str(fr.requester_id),
        recipient_id=str(fr.recipient_id),
        status=fr.status,
    )


@router.get("/requests", response_model=list[FriendRequestResponse])
def list_requests(
    status: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FriendRequestResponse]:
    q = db.query(FriendRequest).filter(
        (FriendRequest.requester_id == user.id) | (FriendRequest.recipient_id == user.id)
    )
    if status:
        q = q.filter(FriendRequest.status == status)
    items = q.all()
    return [
        FriendRequestResponse(
            id=str(item.id),
            requester_id=str(item.requester_id),
            recipient_id=str(item.recipient_id),
            status=item.status,
        )
        for item in items
    ]


@router.post("/requests/{request_id}/accept")
def accept_request(
    request_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    fr = db.query(FriendRequest).filter(FriendRequest.id == request_id).first()
    if not fr or fr.recipient_id != user.id:
        raise HTTPException(status_code=404, detail="request not found")
    fr.status = "accepted"

    a_id = min(str(fr.requester_id), str(fr.recipient_id))
    b_id = max(str(fr.requester_id), str(fr.recipient_id))
    existing = db.query(Friendship).filter(
        Friendship.user_a_id == a_id,
        Friendship.user_b_id == b_id,
    ).first()
    if not existing:
        db.add(Friendship(user_a_id=a_id, user_b_id=b_id))

    db.commit()
    return {"status": "accepted"}


@router.post("/requests/{request_id}/reject")
def reject_request(
    request_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    fr = db.query(FriendRequest).filter(FriendRequest.id == request_id).first()
    if not fr or fr.recipient_id != user.id:
        raise HTTPException(status_code=404, detail="request not found")
    fr.status = "rejected"
    db.commit()
    return {"status": "rejected"}


@router.post("/requests/{request_id}/revoke")
def revoke_request(
    request_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    fr = db.query(FriendRequest).filter(FriendRequest.id == request_id).first()
    if not fr or fr.requester_id != user.id:
        raise HTTPException(status_code=404, detail="request not found")
    fr.status = "revoked"
    db.commit()
    return {"status": "revoked"}


@router.get("", response_model=list[FriendResponse])
def list_friends(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FriendResponse]:
    rows = db.query(Friendship).filter(
        (Friendship.user_a_id == user.id) | (Friendship.user_b_id == user.id)
    ).all()

    friends = []
    for row in rows:
        friend_id = row.user_b_id if row.user_a_id == user.id else row.user_a_id
        friends.append(FriendResponse(user_id=str(friend_id)))
    return friends


@router.delete("/{user_id}")
def unfriend(
    user_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    a_id = min(str(user.id), user_id)
    b_id = max(str(user.id), user_id)
    row = db.query(Friendship).filter(
        Friendship.user_a_id == a_id,
        Friendship.user_b_id == b_id,
    ).first()
    if row:
        db.delete(row)
        db.commit()
    return {"status": "ok"}
