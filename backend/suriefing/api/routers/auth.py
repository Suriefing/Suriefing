"""Kakao OAuth 로그인. 프론트 흐름: /auth/kakao/login 으로 이동 → (카카오) → /auth/kakao/callback → CLIENT_URL/auth/callback#token=JWT"""
import secrets
import zlib
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from suriefing.api.security import create_token, decode_token
from suriefing.api.services import kakao, user_service
from suriefing.shared.config import settings
from suriefing.shared.database import get_db
from suriefing.shared.logger import getLogger

router = APIRouter(prefix='/auth', tags=['auth'])
logger = getLogger(__name__)


def _redirect_with_token(user_id: int) -> RedirectResponse:
    token = create_token(str(user_id), type='access')
    return RedirectResponse(f'{settings.client_url.rstrip("/")}/auth/callback#token={token}')  # 프래그먼트: 서버 로그에 안 남음


def _redirect_with_error(reason: str) -> RedirectResponse:
    return RedirectResponse(f'{settings.client_url.rstrip("/")}/auth/callback?{urlencode({"error": reason})}')


@router.get('/kakao/login', summary='카카오 로그인 시작(브라우저 이동용)')
def kakao_login():
    if not settings.kakao_client_id:
        raise HTTPException(503, 'KAKAO_CLIENT_ID가 설정되지 않았습니다.')
    state = create_token(secrets.token_urlsafe(8), minutes=10, type='state')
    return RedirectResponse(kakao.authorize_url(state))


@router.get('/kakao/callback', summary='카카오 콜백(카카오 콘솔 Redirect URI로 등록)')
def kakao_callback(code: str | None = None, state: str | None = None, error: str | None = None, db: Session = Depends(get_db)):
    if error or not code:
        return _redirect_with_error(error or 'cancelled')
    payload = decode_token(state or '')
    if not payload or payload.get('type') != 'state':
        return _redirect_with_error('invalid_state')
    try:
        me = kakao.fetch_kakao_user(code)
    except httpx.HTTPError as e:
        logger.error('카카오 로그인 실패: %s', e)
        return _redirect_with_error('kakao_failed')
    profile = (me.get('kakao_account') or {}).get('profile') or me.get('properties') or {}
    user = user_service.get_or_create_by_kakao(
        db, me['id'], profile.get('nickname'), profile.get('profile_image_url') or profile.get('profile_image'))
    logger.info('카카오 로그인: user=%s', user.id)
    return _redirect_with_token(user.id)


@router.post('/dev-login', summary='개발용 로그인(DEV_LOGIN_ENABLED=true 일 때만)')
def dev_login(nickname: str = Query('수원이'), db: Session = Depends(get_db)):
    """카카오 키 없이 프론트 개발/테스트용 토큰을 발급한다. 운영에서는 반드시 끈다."""
    if not settings.dev_login_enabled:
        raise HTTPException(404, 'Not Found')
    user = user_service.get_or_create_by_kakao(db, kakao_id=-zlib.crc32(nickname.encode()) - 1, nickname=nickname, image=None)
    return {'access_token': create_token(str(user.id), type='access'), 'token_type': 'bearer'}
