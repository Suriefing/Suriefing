"""JWT 발급/검증."""
from datetime import datetime, timedelta, timezone

import jwt

from suriefing.shared.config import settings


def create_token(subject: str, *, minutes: int | None = None, **claims) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutes or settings.jwt_expire_minutes)
    return jwt.encode({'sub': subject, 'exp': exp, **claims}, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict | None:
    """유효하지 않거나 만료되면 None."""
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None
