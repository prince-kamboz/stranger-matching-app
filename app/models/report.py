from sqlalchemy import Column, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID

from .base import Base, uuid_pk


class Report(Base):
    __tablename__ = "reports"

    id = uuid_pk()
    reporter_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reported_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    match_session_id = Column(UUID(as_uuid=True), ForeignKey("match_sessions.id", ondelete="SET NULL"))
    reason = Column(String, nullable=False)
    details = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_reports_reporter", "reporter_id"),
        Index("ix_reports_reported", "reported_id"),
    )
