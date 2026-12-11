"""Kakao OAuth(인가 코드 방식)."""
from urllib.parse import urlencode

import httpx

from suriefing.shared.config import settings

AUTHORIZE_URL = 'https://kauth.kakao.com/oauth/authorize'
TOKEN_URL = 'https://kauth.kakao.com/oauth/token'
USER_URL = 'https://kapi.kakao.com/v2/user/me'


def authorize_url(state: str) -> str:
    q = {'client_id': settings.kakao_client_id, 'redirect_uri': settings.kakao_redirect_uri, 'response_type': 'code', 'state': state}
    return f'{AUTHORIZE_URL}?{urlencode(q)}'


def fetch_kakao_user(code: str) -> dict:
    """인가 코드 → 액세스 토큰 → 사용자 정보. 실패 시 httpx.HTTPError."""
    data = {'grant_type': 'authorization_code', 'client_id': settings.kakao_client_id,
            'redirect_uri': settings.kakao_redirect_uri, 'code': code}
    if settings.kakao_client_secret:
        data['client_secret'] = settings.kakao_client_secret
    with httpx.Client(timeout=10) as client:
        token = client.post(TOKEN_URL, data=data)
        token.raise_for_status()
        me = client.get(USER_URL, headers={'Authorization': f'Bearer {token.json()["access_token"]}'})
        me.raise_for_status()
        return me.json()
