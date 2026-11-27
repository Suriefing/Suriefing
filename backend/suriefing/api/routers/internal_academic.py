from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.deps import require_internal_key
from suriefing.shared.database import get_db
from suriefing.shared.logger import getLogger
from suriefing.shared.models import AcademicEvent
from suriefing.shared.schemas.ingest import AcademicEventsIn

router = APIRouter(prefix='/internal/academic-events', tags=['internal'], dependencies=[Depends(require_internal_key)])
logger = getLogger(__name__)


@router.put('', summary='학사일정 입력((제목, 시작일) 기준 upsert)')
def put_events(body: AcademicEventsIn, db: Session = Depends(get_db)):
    created = 0
    for e in body.events:
        row = db.scalar(select(AcademicEvent).where(AcademicEvent.title == e.title, AcademicEvent.start_date == e.start_date))
        if row is None:
            row = AcademicEvent(title=e.title, start_date=e.start_date)
            db.add(row)
            created += 1
        row.end_date = e.end_date
    db.commit()
    logger.info('학사일정 입력: 신규 %d건 / 전체 %d건', created, len(body.events))
    return {'created': created, 'total': len(body.events)}
