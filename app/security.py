import os
import time
from dataclasses import dataclass
from typing import Any, Optional

import jwt
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt_sha256"], deprecated="auto")

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change")
JWT_ALG = os.getenv("JWT_ALG", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))


@dataclass
class TokenData:
    sub: str
    typ: str
    exp: int
    jti: Optional[str] = None
    sid: Optional[str] = None


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)


def _now_ts() -> int:
    return int(time.time())


def create_access_token(user_id: str) -> str:
    exp = _now_ts() + ACCESS_TOKEN_EXPIRE_MINUTES * 60
    payload = {"sub": user_id, "typ": "access", "exp": exp}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def create_refresh_token(user_id: str, session_id: str) -> str:
    exp = _now_ts() + REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    payload = {"sub": user_id, "typ": "refresh", "exp": exp, "sid": session_id}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def decode_token(token: str) -> TokenData:
    payload: dict[str, Any] = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    return TokenData(
        sub=payload.get("sub", ""),
        typ=payload.get("typ", ""),
        exp=payload.get("exp", 0),
        jti=payload.get("jti"),
        sid=payload.get("sid"),
    )
