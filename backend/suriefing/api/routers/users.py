from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from suriefing.api.deps import get_current_user
from suriefing.api.schemas.user import ProfileIn, SettingsIn, UserOut
from suriefing.api.services import user_service
from suriefing.shared.database import get_db
from suriefing.shared.logger import getLogger
from suriefing.shared.models import User

router = APIRouter(prefix='/users/me', tags=['users'])
logger = getLogger(__name__)


@router.get('', response_model=UserOut, summary='내 정보(프로필·설정·팔로우 건물)')
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return user_service.to_user_out(db, user)


@router.put('/profile', response_model=UserOut, summary='내 정보 저장(마이 > 저장)')
def update_profile(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for k, v in body.model_dump().items():
        setattr(user.profile, k, v.value if hasattr(v, 'value') else v)
    if user.profile.affiliation != 'undergrad':
        user.profile.grade = None
    db.commit()
    return user_service.to_user_out(db, user)


@router.patch('/settings', response_model=UserOut, summary='앱 설정(알림/테마/언어) 부분 수정')
def update_settings(body: SettingsIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user.settings, k, v.value if hasattr(v, 'value') else v)
    db.commit()
    return user_service.to_user_out(db, user)


@router.delete('', status_code=status.HTTP_204_NO_CONTENT, summary='회원 탈퇴(모든 개인 데이터 삭제)')
def delete_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    logger.info('회원 탈퇴: user=%s', user.id)
    db.delete(user)
    db.commit()
