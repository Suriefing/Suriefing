"""Kakao OAuth 로그인·탈퇴.

로그인: /auth/kakao/login 으로 이동 → (카카오) → /auth/kakao/callback → CLIENT_URL/auth/callback#token=JWT
탈퇴:   POST /auth/kakao/withdraw(Bearer) → 받은 redirect_url 로 이동 → 카카오 재로그인(prompt=login)
        → /auth/kakao/callback 에서 같은 계정인지 확인 → 카카오 연결 끊기 → 계정 삭제 → CLIENT_URL/auth/callback?withdrawn=1
"""
import secrets
import zlib
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from suriefing.api.deps import get_current_user
from suriefing.api.security import create_token, decode_token
from suriefing.api.services import kakao, user_service
from suriefing.shared.config import settings
from suriefing.shared.database import get_db
from suriefing.shared.logger import getLogger
from suriefing.shared.models import User

router = APIRouter(prefix='/auth', tags=['auth'])
logger = getLogger(__name__)


def _redirect_with_token(user_id: int) -> RedirectResponse:
    token = create_token(str(user_id), type='access')
    return RedirectResponse(f'{settings.client_url.rstrip("/")}/auth/callback#token={token}')  # 프래그먼트: 서버 로그에 안 남음


def _redirect_with_error(reason: str, intent: str = 'login') -> RedirectResponse:
    q = {'error': reason} if intent == 'login' else {'error': reason, 'intent': intent}
    return RedirectResponse(f'{settings.client_url.rstrip("/")}/auth/callback?{urlencode(q)}')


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
    if payload.get('intent') == 'withdraw':
        return _withdraw_callback(code, int(payload['uid']), db)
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


class WithdrawStartOut(BaseModel):
    redirect_url: str | None  # 이 주소로 이동해 카카오 재로그인. null 이면 이미 삭제됨(개발용 계정)


@router.post('/kakao/withdraw', response_model=WithdrawStartOut, summary='회원 탈퇴 시작(카카오 재로그인으로 본인 확인)')
def kakao_withdraw(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """탈퇴는 카카오로 다시 로그인해 본인임을 확인한 뒤에만 처리한다(토큰만 탈취돼도 탈퇴되지 않게).
    카카오 연결이 없는 개발용 계정은 바로 삭제한다."""
    if user_service.is_dev_account(user):
        user_service.delete_user(db, user)
        return WithdrawStartOut(redirect_url=None)
    if not settings.kakao_client_id:
        raise HTTPException(503, 'KAKAO_CLIENT_ID가 설정되지 않았습니다.')
    state = create_token(secrets.token_urlsafe(8), minutes=10, type='state', intent='withdraw', uid=user.id)
    return WithdrawStartOut(redirect_url=kakao.authorize_url(state, reauth=True))


def _withdraw_callback(code: str, user_id: int, db: Session) -> RedirectResponse:
    user = db.get(User, user_id)
    if user is None:  # 이미 탈퇴함
        return RedirectResponse(f'{settings.client_url.rstrip("/")}/auth/callback?withdrawn=1')
    try:
        access_token = kakao.exchange_token(code)
        me = kakao.fetch_user(access_token)
    except httpx.HTTPError as e:
        logger.error('탈퇴 재인증 실패: %s', e)
        return _redirect_with_error('kakao_failed', 'withdraw')
    if me.get('id') != user.kakao_id:
        # 다른 카카오 계정으로 로그인함 → 탈퇴하지 않는다
        logger.warning('탈퇴 재인증 계정 불일치: user=%s', user.id)
        return _redirect_with_error('account_mismatch', 'withdraw')
    try:
        kakao.unlink(access_token)
    except httpx.HTTPError as e:
        # 연결 끊기에 실패해도 개인 데이터 삭제는 진행한다 (연결은 카카오 계정 설정에서도 끊을 수 있다)
        logger.error('카카오 연결 끊기 실패: user=%s %s', user.id, e)
    user_service.delete_user(db, user)
    return RedirectResponse(f'{settings.client_url.rstrip("/")}/auth/callback?withdrawn=1')
