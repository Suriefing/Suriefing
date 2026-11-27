from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from suriefing.api.deps import get_optional_user
from suriefing.api.schemas.home import HomeOut
from suriefing.api.services.home_service import build_home
from suriefing.shared.database import get_db
from suriefing.shared.models import User

router = APIRouter(prefix='/home', tags=['home'])


@router.get('', response_model=HomeOut, summary='홈 브리핑(새 공지·이번 주 마감·다가오는 일정·오늘 학식)')
def home(user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    return build_home(db, user)
