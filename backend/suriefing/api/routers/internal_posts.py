"""크롤러 → API: 공지 입력. X-API-Key 필요."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from suriefing.api.deps import require_internal_key
from suriefing.api.services import ingest_posts, notifier
from suriefing.shared.database import get_db
from suriefing.shared.schemas.ingest import FilterNewIn, FilterNewOut, PostIn, PostUpsertOut

router = APIRouter(prefix='/internal/posts', tags=['internal'], dependencies=[Depends(require_internal_key)])


@router.post('/filter-new', response_model=FilterNewOut, summary='아직 DB에 없는 공지만 골라내기')
def filter_new(body: FilterNewIn, db: Session = Depends(get_db)):
    return FilterNewOut(new=ingest_posts.find_new(db, body))


@router.post('', response_model=PostUpsertOut, summary='공지 저장(신규면 푸시 알림 예약)')
def upsert(body: PostIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    try:
        post, created = ingest_posts.upsert_post(db, body)
    except ValueError as e:
        raise HTTPException(422, str(e))
    if created:
        background.add_task(notifier.notify_new_post, post.id)
    return PostUpsertOut(id=post.id, created=created)
