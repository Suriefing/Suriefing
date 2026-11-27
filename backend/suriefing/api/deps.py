"""라우터 공통 의존성: 현재 사용자, 크롤러 인증."""
import hmac

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from suriefing.api.security import decode_token
from suriefing.shared.config import settings
from suriefing.shared.database import get_db
from suriefing.shared.models import User

_bearer = HTTPBearer(auto_error=False)


def get_optional_user(
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)
) -> User | None:
    """로그인하지 않아도 되는 API용. 토큰이 있으면 사용자, 없으면 None."""
    if not cred:
        return None
    payload = decode_token(cred.credentials)
    if not payload or payload.get('type') != 'access':
        return None
    return db.get(User, int(payload['sub']))


def get_current_user(user: User | None = Depends(get_optional_user)) -> User:
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, '로그인이 필요합니다.', headers={'WWW-Authenticate': 'Bearer'})
    return user


def require_internal_key(x_api_key: str = Header(default='')) -> None:
    """크롤러 → API 입력용. X-API-Key 헤더가 .env의 INTERNAL_API_KEY와 같아야 한다."""
    if not hmac.compare_digest(x_api_key, settings.internal_api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, '유효하지 않은 API 키입니다.')
