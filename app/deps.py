from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import User
from app.security import TokenData, decode_token

security = HTTPBearer()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    token = creds.credentials
    try:
        data: TokenData = decode_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="invalid token")

    if data.typ != "access" or not data.sub:
        raise HTTPException(status_code=401, detail="invalid token")

    user = db.query(User).filter(User.id == data.sub).first()
    if not user:
        raise HTTPException(status_code=401, detail="user not found")
    return user
