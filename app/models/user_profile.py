from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.types import JSON

from .base import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    user_name = Column(String, unique=True, nullable=False)
    display_name = Column(String, nullable=False)
    avatar_url = Column(String)
    bio = Column(Text)
    gender = Column(String)
    age = Column(Integer)
    country = Column(String)
    city = Column(String)
    interests = Column(JSON)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
