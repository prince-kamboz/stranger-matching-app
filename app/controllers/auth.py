import hashlib
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import User, UserProfile, UserSession
from app.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    user_name: str
    display_name: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class MeResponse(BaseModel):
    id: str
    email: EmailStr
    user_name: str
    display_name: str


def _hash_refresh(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@router.post("/register", response_model=AuthResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="email already in use")

    profile_existing = db.query(UserProfile).filter(UserProfile.user_name == req.user_name).first()
    if profile_existing:
        raise HTTPException(status_code=400, detail="user_name already in use")

    user = User(
        email=req.email,
        password_hash=hash_password(req.password),
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        user_name=req.user_name,
        display_name=req.display_name,
    )
    db.add(profile)

    session_id = str(uuid.uuid4())
    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id), session_id)

    session = UserSession(
        id=session_id,
        user_id=user.id,
        refresh_token_hash=_hash_refresh(refresh_token),
        created_at=datetime.utcnow(),
        last_seen_at=datetime.utcnow(),
    )
    db.add(session)
    db.commit()

    return AuthResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/login", response_model=AuthResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid credentials")

    session_id = str(uuid.uuid4())
    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id), session_id)

    session = UserSession(
        id=session_id,
        user_id=user.id,
        refresh_token_hash=_hash_refresh(refresh_token),
        created_at=datetime.utcnow(),
        last_seen_at=datetime.utcnow(),
    )
    db.add(session)
    db.commit()

    return AuthResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=AuthResponse)
def refresh(req: RefreshRequest, db: Session = Depends(get_db)) -> AuthResponse:
    try:
        token_data = decode_token(req.refresh_token)
    except Exception:
        raise HTTPException(status_code=401, detail="invalid refresh token")

    if token_data.typ != "refresh" or not token_data.sub or not token_data.sid:
        raise HTTPException(status_code=401, detail="invalid refresh token")

    session = db.query(UserSession).filter(UserSession.id == token_data.sid).first()
    if not session or session.revoked_at is not None:
        raise HTTPException(status_code=401, detail="session revoked")

    if session.refresh_token_hash != _hash_refresh(req.refresh_token):
        raise HTTPException(status_code=401, detail="token mismatch")

    access_token = create_access_token(token_data.sub)
    new_refresh = create_refresh_token(token_data.sub, token_data.sid)
    session.refresh_token_hash = _hash_refresh(new_refresh)
    session.last_seen_at = datetime.utcnow()
    db.commit()

    return AuthResponse(access_token=access_token, refresh_token=new_refresh)


@router.post("/logout")
def logout(req: RefreshRequest, db: Session = Depends(get_db)) -> dict:
    try:
        token_data = decode_token(req.refresh_token)
    except Exception:
        raise HTTPException(status_code=401, detail="invalid refresh token")

    if not token_data.sid:
        raise HTTPException(status_code=401, detail="invalid refresh token")

    session = db.query(UserSession).filter(UserSession.id == token_data.sid).first()
    if not session:
        return {"status": "ok"}
    session.revoked_at = datetime.utcnow()
    db.commit()
    return {"status": "ok"}


@router.get("/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MeResponse:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    return MeResponse(
        id=str(user.id),
        email=user.email,
        user_name=profile.user_name if profile else "",
        display_name=profile.display_name if profile else "",
    )
