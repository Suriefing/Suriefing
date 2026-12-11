"""사용자 생성/조회와 응답 조립."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.schemas.user import ProfileOut, SettingsOut, UserOut
from suriefing.shared.logger import getLogger
from suriefing.shared.models import User, UserBuilding, UserProfile, UserSettings
from suriefing.shared.time_utils import utcnow

logger = getLogger(__name__)


def get_or_create_by_kakao(db: Session, kakao_id: int, nickname: str | None, image: str | None) -> User:
    if image and image.startswith('http://'):
        image = 'https://' + image[len('http://'):]  # 카카오 CDN 은 https 도 된다. http 이미지는 https 페이지에서 막힌다
    user = db.scalar(select(User).where(User.kakao_id == kakao_id))
    if user is None:
        user = User(kakao_id=kakao_id, nickname=nickname or '수원이', profile_image=image,
                    profile=UserProfile(), settings=UserSettings())
        db.add(user)
        logger.info('신규 가입: kakao_id=%s', kakao_id)
    elif nickname and user.nickname == '수원이':    # 기본값이던 계정은 카카오 닉네임을 받으면 채운다 (직접 바꾼 이름은 유지)
        user.nickname = nickname
    user.last_login_at = utcnow()
    if image:
        user.profile_image = image
    db.commit()
    return user


def is_dev_account(user: User) -> bool:
    """개발용 로그인(POST /auth/dev-login)으로 만든 계정 — 카카오 회원번호가 음수다"""
    return user.kakao_id < 0


def delete_user(db: Session, user: User) -> None:
    """회원 탈퇴: 프로필·설정·일정·팔로우·읽음·알림 구독·알림 이력이 연쇄 삭제된다"""
    logger.info('회원 탈퇴: user=%s', user.id)
    db.delete(user)
    db.commit()


def profile_completed(p: UserProfile) -> bool:
    """교직원은 소속만 고르면 완료. 학생은 전공 필수, 재학·휴학 중인 학부생은 학년까지."""
    if p.affiliation == 'staff':
        return True
    if not p.major:
        return False
    if p.affiliation == 'undergrad' and p.enrollment_status != 'graduated':
        return p.grade is not None
    return True


def to_user_out(db: Session, user: User) -> UserOut:
    ids = list(db.scalars(select(UserBuilding.building_id).where(UserBuilding.user_id == user.id)))
    return UserOut(id=user.id, nickname=user.nickname, profile_image=user.profile_image,
                   profile=ProfileOut.model_validate(user.profile), settings=SettingsOut.model_validate(user.settings),
                   profile_completed=profile_completed(user.profile), followed_building_ids=ids)
