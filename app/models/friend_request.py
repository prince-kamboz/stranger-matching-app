from sqlalchemy import Column, DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from .base import Base, uuid_pk


class FriendRequest(Base):
    __tablename__ = "friend_requests"

    id = uuid_pk()
    requester_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    recipient_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status = Column(String, nullable=False, server_default="pending")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    responded_at = Column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("requester_id", "recipient_id", name="uq_friend_requests"),
        Index("ix_friend_requests_requester", "requester_id", "status"),
        Index("ix_friend_requests_recipient", "recipient_id", "status"),
    )
