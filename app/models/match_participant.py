from sqlalchemy import Column, DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from .base import Base, uuid_pk


class MatchParticipant(Base):
    __tablename__ = "match_participants"

    id = uuid_pk()
    match_session_id = Column(UUID(as_uuid=True), ForeignKey("match_sessions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    joined_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    left_at = Column(DateTime(timezone=True))
    left_reason = Column(String)

    __table_args__ = (
        UniqueConstraint("match_session_id", "user_id", name="uq_match_participants"),
        Index("ix_match_participants_match_user", "match_session_id", "user_id"),
    )
