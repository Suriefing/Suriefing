"""Kakao OAuth(인가 코드 방식)."""
from urllib.parse import urlencode

import httpx

from suriefing.shared.config import settings

AUTHORIZE_URL = 'https://kauth.kakao.com/oauth/authorize'
TOKEN_URL = 'https://kauth.kakao.com/oauth/token'
USER_URL = 'https://kapi.kakao.com/v2/user/me'
UNLINK_URL = 'https://kapi.kakao.com/v1/user/unlink'


def authorize_url(state: str, *, reauth: bool = False) -> str:
    """reauth=True 면 카카오에 이미 로그인돼 있어도 다시 로그인하게 한다(prompt=login, 탈퇴 전 본인 확인)."""
    q = {'client_id': settings.kakao_client_id, 'redirect_uri': settings.kakao_redirect_uri, 'response_type': 'code', 'state': state}
    if reauth:
        q['prompt'] = 'login'
    return f'{AUTHORIZE_URL}?{urlencode(q)}'


def exchange_token(code: str) -> str:
    """인가 코드 → 카카오 액세스 토큰. 실패 시 httpx.HTTPError."""
    data = {'grant_type': 'authorization_code', 'client_id': settings.kakao_client_id,
            'redirect_uri': settings.kakao_redirect_uri, 'code': code}
    if settings.kakao_client_secret:
        data['client_secret'] = settings.kakao_client_secret
    with httpx.Client(timeout=10) as client:
        r = client.post(TOKEN_URL, data=data)
        r.raise_for_status()
        return r.json()['access_token']


def fetch_user(access_token: str) -> dict:
    with httpx.Client(timeout=10) as client:
        r = client.get(USER_URL, headers={'Authorization': f'Bearer {access_token}'})
        r.raise_for_status()
        return r.json()


def unlink(access_token: str) -> None:
    """카카오 계정과 이 앱의 연결 끊기(회원 탈퇴). 사용자 토큰으로 호출하므로 Admin 키가 필요 없다."""
    with httpx.Client(timeout=10) as client:
        client.post(UNLINK_URL, headers={'Authorization': f'Bearer {access_token}'}).raise_for_status()


def fetch_kakao_user(code: str) -> dict:
    """인가 코드 → 액세스 토큰 → 사용자 정보. 실패 시 httpx.HTTPError."""
    return fetch_user(exchange_token(code))
