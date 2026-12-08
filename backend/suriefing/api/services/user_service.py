"""사용자 생성/조회와 응답 조립."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.schemas.user import ProfileOut, SettingsOut, UserOut
from suriefing.shared.logger import getLogger
from suriefing.shared.models import User, UserBuilding, UserProfile, UserSettings
from suriefing.shared.time_utils import utcnow

logger = getLogger(__name__)


def get_or_create_by_kakao(db: Session, kakao_id: int, nickname: str | None, image: str | None) -> User:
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


def profile_completed(p: UserProfile) -> bool:
    """학부생은 전공+학년, 그 외는 전공을 입력했으면 완료로 본다."""
    if not p.major:
        return False
    return p.grade is not None if p.affiliation == 'undergrad' else True


def to_user_out(db: Session, user: User) -> UserOut:
    ids = list(db.scalars(select(UserBuilding.building_id).where(UserBuilding.user_id == user.id)))
    return UserOut(id=user.id, nickname=user.nickname, profile_image=user.profile_image,
                   profile=ProfileOut.model_validate(user.profile), settings=SettingsOut.model_validate(user.settings),
                   profile_completed=profile_completed(user.profile), followed_building_ids=ids)
