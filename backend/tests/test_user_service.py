"""카카오 로그인 시 사용자 생성/닉네임 갱신."""
from suriefing.api.services import user_service
from suriefing.shared.database import SessionLocal


def test_nickname_default_then_refreshed_on_next_login(client):
    with SessionLocal() as db:
        # 닉네임 동의항목이 꺼져 있어 카카오가 닉네임을 주지 않은 경우 → 기본 닉네임
        user = user_service.get_or_create_by_kakao(db, 12345, None, None)
        assert user.nickname == '수원이'
        # 이후 동의항목을 켜서 닉네임이 오면 갱신된다
        user = user_service.get_or_create_by_kakao(db, 12345, '민찬', None)
        assert user.nickname == '민찬'
        # 다시 닉네임 없이 로그인해도 이미 받은 닉네임은 유지
        user = user_service.get_or_create_by_kakao(db, 12345, None, None)
        assert user.nickname == '민찬'
