from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID

from .base import Base, uuid_pk


class ConnectionLog(Base):
    __tablename__ = "connection_logs"

    id = uuid_pk()
    match_session_id = Column(UUID(as_uuid=True), ForeignKey("match_sessions.id", ondelete="CASCADE"), nullable=False)
    user_a_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user_b_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ended_at = Column(DateTime(timezone=True))
    duration_seconds = Column(Integer)
    end_reason = Column(String)

    __table_args__ = (
        Index("ix_connection_logs_user_a", "user_a_id", "started_at"),
        Index("ix_connection_logs_user_b", "user_b_id", "started_at"),
        Index("ix_connection_logs_match", "match_session_id"),
    )
