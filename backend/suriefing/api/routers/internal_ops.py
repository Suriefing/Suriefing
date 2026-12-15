"""크롤러 실행 이력 기록, 일정 알림 실행."""
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from suriefing.api.deps import require_internal_key
from suriefing.api.services import notifier
from suriefing.shared.database import get_db
from suriefing.shared.models import CrawlRun
from suriefing.shared.schemas.ingest import CrawlRunIn
from suriefing.shared.time_utils import to_utc_naive

router = APIRouter(prefix='/internal', tags=['internal'], dependencies=[Depends(require_internal_key)])


@router.post('/crawl-runs', summary='크롤러 소스별 실행 결과 기록')
def record_run(body: CrawlRunIn, db: Session = Depends(get_db)):
    db.add(CrawlRun(**{**body.model_dump(), 'started_at': to_utc_naive(body.started_at)}))
    db.commit()
    return {'ok': True}


@router.post('/reminders/run', summary='담은 일정 D-n 푸시 알림 실행(매일 1회 호출)')
def run_reminders(background: BackgroundTasks):
    background.add_task(notifier.run_reminders)
    return {'queued': True}


@router.post('/notify/new-posts', summary='새 공지 + 팔로우한 건물 소식(정전·단수·공사) 푸시 알림 실행(크롤링이 끝난 뒤 1회 호출. 여러 건이면 한 통으로 묶음)')
def notify_new_posts(background: BackgroundTasks):
    background.add_task(notifier.run_crawl_notifications)
    return {'queued': True}
