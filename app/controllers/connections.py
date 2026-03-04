from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import ConnectionLog, User, UserProfile

router = APIRouter(prefix="/logs", tags=["logs"])


class ConnectionLogResponse(BaseModel):
    match_session_id: str
    peer_user_id: str
    peer_user_name: str | None = None
    peer_display_name: str | None = None
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: int


@router.get("/connections", response_model=list[ConnectionLogResponse])
def list_connections(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConnectionLogResponse]:
    rows = db.query(ConnectionLog).filter(
        (ConnectionLog.user_a_id == user.id) | (ConnectionLog.user_b_id == user.id)
    ).order_by(ConnectionLog.started_at.desc()).all()

    results: list[ConnectionLogResponse] = []
    now = datetime.now(timezone.utc)

    for row in rows:
        peer_id = row.user_b_id if row.user_a_id == user.id else row.user_a_id
        profile = db.query(UserProfile).filter(UserProfile.user_id == peer_id).first()
        ended_at = row.ended_at
        duration = row.duration_seconds
        if duration is None:
            end_ts = ended_at or now
            duration = int((end_ts - row.started_at).total_seconds())

        results.append(
            ConnectionLogResponse(
                match_session_id=str(row.match_session_id),
                peer_user_id=str(peer_id),
                peer_user_name=profile.user_name if profile else None,
                peer_display_name=profile.display_name if profile else None,
                started_at=row.started_at,
                ended_at=ended_at,
                duration_seconds=duration,
            )
        )

    return results
