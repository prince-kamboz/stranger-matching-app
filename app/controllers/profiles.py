from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import User, UserProfile

router = APIRouter(prefix="/profiles", tags=["profiles"])


class ProfileResponse(BaseModel):
    user_id: str
    user_name: str
    display_name: str
    avatar_url: str | None = None
    bio: str | None = None
    gender: str | None = None
    age: int | None = None
    country: str | None = None
    city: str | None = None
    interests: list[str] | None = None


class ProfileUpdate(BaseModel):
    user_name: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None
    bio: str | None = None
    gender: str | None = None
    age: int | None = None
    country: str | None = None
    city: str | None = None
    interests: list[str] | None = None


@router.get("/me", response_model=ProfileResponse)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ProfileResponse:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="profile not found")
    return ProfileResponse(
        user_id=str(profile.user_id),
        user_name=profile.user_name,
        display_name=profile.display_name,
        avatar_url=profile.avatar_url,
        bio=profile.bio,
        gender=profile.gender,
        age=profile.age,
        country=profile.country,
        city=profile.city,
        interests=profile.interests,
    )


@router.put("/me", response_model=ProfileResponse)
def update_me(
    payload: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="profile not found")

    if payload.user_name and payload.user_name != profile.user_name:
        existing = db.query(UserProfile).filter(UserProfile.user_name == payload.user_name).first()
        if existing:
            raise HTTPException(status_code=400, detail="user_name already in use")
        profile.user_name = payload.user_name

    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "user_name":
            continue
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return ProfileResponse(
        user_id=str(profile.user_id),
        user_name=profile.user_name,
        display_name=profile.display_name,
        avatar_url=profile.avatar_url,
        bio=profile.bio,
        gender=profile.gender,
        age=profile.age,
        country=profile.country,
        city=profile.city,
        interests=profile.interests,
    )


@router.get("/{user_id}", response_model=ProfileResponse)
def get_public(user_id: str, db: Session = Depends(get_db)) -> ProfileResponse:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="profile not found")
    return ProfileResponse(
        user_id=str(profile.user_id),
        user_name=profile.user_name,
        display_name=profile.display_name,
        avatar_url=profile.avatar_url,
        bio=profile.bio,
        gender=profile.gender,
        age=profile.age,
        country=profile.country,
        city=profile.city,
        interests=profile.interests,
    )
