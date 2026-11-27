from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from suriefing.api.deps import get_optional_user
from suriefing.api.schemas.schedule import EventOut, MonthOut
from suriefing.api.services import schedule
from suriefing.shared.database import get_db
from suriefing.shared.models import User
from suriefing.shared.time_utils import today_kst

router = APIRouter(prefix='/schedule', tags=['schedule'])


@router.get('/month', response_model=MonthOut, summary='월간 달력(내가 담은 일정 + 학사일정)')
def month(year: int | None = Query(None, ge=2000, le=2100), month: int | None = Query(None, ge=1, le=12),
          user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    t: date = today_kst()
    y, m = year or t.year, month or t.month
    return MonthOut(year=y, month=m, events=schedule.month_events(db, user, y, m))


@router.get('/upcoming', response_model=list[EventOut], summary='다가오는 일정')
def upcoming(limit: int = Query(10, ge=1, le=50), user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    return schedule.upcoming(db, user, limit=limit)
