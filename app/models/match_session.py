from sqlalchemy import Column, DateTime, Index, String, func

from .base import Base, uuid_pk


class MatchSession(Base):
    __tablename__ = "match_sessions"

    id = uuid_pk()
    room_name = Column(String, unique=True, nullable=False)
    status = Column(String, nullable=False, server_default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ended_at = Column(DateTime(timezone=True))

    __table_args__ = (
        Index("ix_match_sessions_status_created_at", "status", "created_at"),
    )
