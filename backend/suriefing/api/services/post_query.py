"""공지 목록 조회: 채널/검색/정렬/페이지."""
from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from suriefing.shared.config import settings
from suriefing.shared.enums import PostSort
from suriefing.api.services import relevance
from suriefing.shared.models import Channel, Post, PostBookmark, PostRead, UserProfile
from suriefing.shared.time_utils import today_kst, utcnow

MAX_CANDIDATES = 500  # 중요도순은 파이썬에서 점수를 매기므로, 최신 N건 안에서만 정렬한다


def unread_condition(user_id: int):
    """'읽지 않은 공지': 최근 UNREAD_DAYS 안에 올라왔고 이 사용자가 아직 열어보지 않은 글"""
    read = select(PostRead.post_id).where(PostRead.user_id == user_id)
    return Post.posted_at >= utcnow() - timedelta(days=settings.unread_days), Post.id.not_in(read)


IMPORTANT_LEVELS = ('urgent', 'required')  # 홈의 '중요' 배지가 붙는 중요도


def _filtered(channel: str | None, q: str | None, building_id: int | None, unread_for: int | None = None,
              important: bool = False, bookmarked_by: int | None = None):
    stmt = select(Post).join(Channel).where(Channel.is_active.is_(True))
    if important:
        stmt = stmt.where(Post.importance.in_(IMPORTANT_LEVELS))
    if unread_for is not None:
        stmt = stmt.where(*unread_condition(unread_for))
    if bookmarked_by is not None:
        stmt = stmt.where(Post.id.in_(select(PostBookmark.post_id).where(PostBookmark.user_id == bookmarked_by)))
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
    page: int, size: int, building_id: int | None = None, unread_for: int | None = None,
    important: bool = False, for_me: bool = False, bookmarked_by: int | None = None,
) -> tuple[list[Post], int]:
    """bookmarked_by: 이 사용자가 별표로 저장한 공지만. important: 긴급·필수만. for_me: 내 정보와 맞는 공지(matches_me)만 — 대상 판정이 파이썬이라 최근 N건 안에서 거른다"""
    stmt = _filtered(channel, q, building_id, unread_for, important, bookmarked_by)
    if for_me:
        return _list_for_me(db, stmt, profile, sort, page, size)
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


def _list_for_me(db: Session, stmt, profile: UserProfile | None, sort: PostSort, page: int, size: int) -> tuple[list[Post], int]:
    load = (selectinload(Post.channel), selectinload(Post.buildings))
    today = today_kst()
    if sort == PostSort.DEADLINE:
        stmt = stmt.where(Post.deadline >= today).order_by(Post.deadline, Post.posted_at.desc())
    else:
        stmt = stmt.order_by(Post.posted_at.desc(), Post.id.desc())
    posts = [p for p in db.scalars(stmt.options(*load).limit(MAX_CANDIDATES)) if relevance.target_matches(profile, p.target)]
    if sort == PostSort.IMPORTANCE:
        posts.sort(key=lambda p: (relevance.score(p, profile, today), p.posted_at), reverse=True)
    offset = (page - 1) * size
    return posts[offset:offset + size], len(posts)
