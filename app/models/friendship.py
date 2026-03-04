from sqlalchemy import Column, DateTime, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from .base import Base, uuid_pk


class Friendship(Base):
    __tablename__ = "friendships"

    id = uuid_pk()
    user_a_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user_b_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("user_a_id", "user_b_id", name="uq_friendships"),
        Index("ix_friendships_user_a", "user_a_id"),
        Index("ix_friendships_user_b", "user_b_id"),
    )
