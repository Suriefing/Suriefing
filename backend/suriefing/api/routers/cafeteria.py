from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from suriefing.api.schemas.cafeteria import CafeteriaOut, CafeteriaWeekOut
from suriefing.api.services import cafeteria
from suriefing.shared.database import get_db
from suriefing.shared.time_utils import today_kst

router = APIRouter(prefix='/cafeteria', tags=['cafeteria'])


@router.get('', response_model=CafeteriaOut, summary='하루 식단(식당별)')
def day(date_: date | None = Query(None, alias='date', description='YYYY-MM-DD, 기본 오늘'), db: Session = Depends(get_db)):
    return cafeteria.day_menu(db, date_ or today_kst())


@router.get('/week', response_model=CafeteriaWeekOut, summary='주간 식단(월~일, 학식 화면의 날짜 탭용)')
def week(date_: date | None = Query(None, alias='date', description='이 날짜가 속한 주'), db: Session = Depends(get_db)):
    return cafeteria.week_menu(db, date_ or today_kst())
