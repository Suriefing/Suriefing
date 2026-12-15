"""크롤러 → API: 공지 입력. X-API-Key 필요."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from suriefing.api.deps import require_internal_key
from suriefing.api.services import ingest_posts
from suriefing.shared.database import get_db
from suriefing.shared.schemas.ingest import FilterNewIn, FilterNewOut, PostIn, PostUpsertOut

router = APIRouter(prefix='/internal/posts', tags=['internal'], dependencies=[Depends(require_internal_key)])


@router.post('/filter-new', response_model=FilterNewOut, summary='아직 DB에 없는 공지만 골라내기')
def filter_new(body: FilterNewIn, db: Session = Depends(get_db)):
    return FilterNewOut(new=ingest_posts.find_new(db, body))


@router.post('', response_model=PostUpsertOut, summary='공지 저장(푸시 알림은 크롤링이 끝난 뒤 /internal/notify/new-posts 로 한 번에 보낸다)')
def upsert(body: PostIn, db: Session = Depends(get_db)):
    try:
        post, created = ingest_posts.upsert_post(db, body)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return PostUpsertOut(id=post.id, created=created)
