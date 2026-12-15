"""크롤러 → API: 공지 입력. X-API-Key 필요."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from suriefing.api.deps import require_internal_key
from suriefing.api.services import building_linker, ingest_posts
from suriefing.shared.database import get_db
from suriefing.shared.schemas.ingest import FilterNewIn, FilterNewOut, PostIn, PostUpsertOut

router = APIRouter(prefix='/internal/posts', tags=['internal'], dependencies=[Depends(require_internal_key)])


@router.post('/filter-new', response_model=FilterNewOut, response_model_exclude_none=True, summary='아직 DB에 없는 공지만 골라내기')
def filter_new(body: FilterNewIn, db: Session = Depends(get_db)):
    return FilterNewOut(new=ingest_posts.find_new(db, body))


@router.post('', response_model=PostUpsertOut, summary='공지 저장(푸시 알림은 크롤링이 끝난 뒤 /internal/notify/new-posts 로 한 번에 보낸다)')
def upsert(body: PostIn, db: Session = Depends(get_db)):
    try:
        post, created = ingest_posts.upsert_post(db, body)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return PostUpsertOut(id=post.id, created=created)


@router.post('/dedupe', summary='이미 저장된 중복 공지 정리(다른 게시판의 같은 글). apply=false 는 대상만 보여 준다')
def dedupe(apply: bool = False, db: Session = Depends(get_db)):
    items = ingest_posts.dedupe_existing(db, apply)
    return {'applied': apply, 'count': len(items), 'items': items}


@router.post('/relink-buildings', summary='저장된 공지의 건물 연결을 현재 기준으로 다시 계산(AI 재분석 없음). apply=false 는 바뀔 공지만 보여 준다')
def relink_buildings(apply: bool = False, db: Session = Depends(get_db)):
    items = building_linker.relink_all(db, apply)
    return {'applied': apply, 'count': len(items), 'items': items}
