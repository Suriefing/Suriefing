from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from suriefing.api.deps import get_current_user
from suriefing.api.schemas.user import ProfileIn, SettingsIn, UserOut
from suriefing.api.services import user_service
from suriefing.shared.database import get_db
from suriefing.shared.models import User

router = APIRouter(prefix='/users/me', tags=['users'])


@router.get('', response_model=UserOut, summary='내 정보(프로필·설정·팔로우 건물)')
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return user_service.to_user_out(db, user)


@router.put('/profile', response_model=UserOut, summary='내 정보 저장(마이 > 저장)')
def update_profile(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for k, v in body.model_dump().items():
        setattr(user.profile, k, v.value if hasattr(v, 'value') else v)
    p = user.profile
    if p.affiliation != 'undergrad' or p.enrollment_status == 'graduated':
        p.grade = None      # 학년은 재학·휴학 중인 학부생만
    if p.affiliation == 'staff':
        p.major = None      # 교직원은 소속 부서를 받지 않는다
    db.commit()
    return user_service.to_user_out(db, user)


@router.patch('/settings', response_model=UserOut, summary='앱 설정(알림/테마/언어) 부분 수정')
def update_settings(body: SettingsIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user.settings, k, v.value if hasattr(v, 'value') else v)
    db.commit()
    return user_service.to_user_out(db, user)


@router.delete('', status_code=status.HTTP_204_NO_CONTENT, summary='회원 탈퇴 — 개발용 계정만. 카카오 계정은 POST /auth/kakao/withdraw')
def delete_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user_service.is_dev_account(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, '카카오로 다시 로그인해 본인 확인 후 탈퇴할 수 있습니다. (POST /auth/kakao/withdraw)')
    user_service.delete_user(db, user)
