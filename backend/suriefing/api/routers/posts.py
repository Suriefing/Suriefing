from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from suriefing.api.deps import get_optional_user
from suriefing.api.schemas.post import PostDetailOut, PostListOut
from suriefing.api.services import post_presenter, post_query
from suriefing.shared.config import settings
from suriefing.shared.database import get_db
from suriefing.shared.enums import PostSort
from suriefing.shared.models import Post, User, UserEvent

router = APIRouter(prefix='/posts', tags=['posts'])


def _saved_ids(db: Session, user: User | None) -> set[int] | None:
    if not user:
        return None
    return set(db.scalars(select(UserEvent.post_id).where(UserEvent.user_id == user.id, UserEvent.post_id.is_not(None))))


@router.get('', response_model=PostListOut, summary='공지 목록(홈)')
def list_posts(
    channel: str | None = Query(None, description='채널 key (예: dorm). 없으면 전체'),
    sort: PostSort = Query(PostSort.IMPORTANCE, description='importance(중요도순) | latest(최신순) | deadline(마감임박순)'),
    q: str | None = Query(None, min_length=1, max_length=100, description='제목/요약/본문 검색'),
    building_id: int | None = Query(None, description='캠퍼스맵: 이 건물 관련 공지만'),
    page: int = Query(1, ge=1),
    size: int = Query(settings.default_page_size, ge=1, le=100),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    profile = user.profile if user else None
    posts, total = post_query.list_posts(db, profile, channel=channel, q=q, sort=sort, page=page, size=size, building_id=building_id)
    saved = _saved_ids(db, user)
    return PostListOut(items=[post_presenter.to_post_out(p, profile, saved) for p in posts], total=total, page=page, size=size)


@router.get('/{post_id}', response_model=PostDetailOut, summary='공지 상세(AI 요약 + 본문)')
def get_post(post_id: int, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    post = db.scalar(select(Post).where(Post.id == post_id).options(selectinload(Post.channel), selectinload(Post.buildings)))
    if post is None:
        raise HTTPException(404, '공지를 찾을 수 없습니다.')
    return post_presenter.to_post_detail(post, user.profile if user else None, _saved_ids(db, user))
