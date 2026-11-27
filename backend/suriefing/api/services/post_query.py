"""공지 목록 조회: 채널/검색/정렬/페이지."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from suriefing.shared.enums import PostSort
from suriefing.api.services import relevance
from suriefing.shared.models import Channel, Post, UserProfile
from suriefing.shared.time_utils import today_kst

MAX_CANDIDATES = 500  # 중요도순은 파이썬에서 점수를 매기므로, 최신 N건 안에서만 정렬한다


def _filtered(channel: str | None, q: str | None, building_id: int | None):
    stmt = select(Post).join(Channel).where(Channel.is_active.is_(True))
    if channel:
        stmt = stmt.where(Channel.key == channel)
    if q:
        like = f'%{q}%'
        stmt = stmt.where(or_(Post.title.like(like), Post.summary.like(like), Post.content.like(like)))
    if building_id:
        stmt = stmt.where(Post.buildings.any(id=building_id))
    return stmt


def list_posts(
    db: Session, profile: UserProfile | None, *, channel: str | None, q: str | None, sort: PostSort,
    page: int, size: int, building_id: int | None = None,
) -> tuple[list[Post], int]:
    stmt = _filtered(channel, q, building_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    load = (selectinload(Post.channel), selectinload(Post.buildings))
    offset = (page - 1) * size
    today = today_kst()

    if sort == PostSort.DEADLINE:      # 마감 임박순: 마감이 아직 안 지난 글만
        stmt = stmt.where(Post.deadline >= today).order_by(Post.deadline, Post.posted_at.desc())
        total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
        return list(db.scalars(stmt.options(*load).offset(offset).limit(size))), total

    if sort == PostSort.LATEST:
        stmt = stmt.order_by(Post.posted_at.desc(), Post.id.desc())
        return list(db.scalars(stmt.options(*load).offset(offset).limit(size))), total

    # 중요도순
    candidates = list(db.scalars(stmt.options(*load).order_by(Post.posted_at.desc(), Post.id.desc()).limit(MAX_CANDIDATES)))
    candidates.sort(key=lambda p: (relevance.score(p, profile, today), p.posted_at), reverse=True)
    return candidates[offset:offset + size], total
