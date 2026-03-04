from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.types import JSON

from .base import Base


class ConnectionEvent(Base):
    __tablename__ = "connection_events"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    match_session_id = Column(UUID(as_uuid=True), ForeignKey("match_sessions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(String, nullable=False)
    event_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    payload = Column(JSON)

    __table_args__ = (
        Index("ix_connection_events_session_time", "match_session_id", "event_at"),
        Index("ix_connection_events_user_time", "user_id", "event_at"),
    )
