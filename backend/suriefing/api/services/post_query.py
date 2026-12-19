"""공지 목록 조회: 채널/검색/정렬/페이지."""
from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, contains_eager, defer, selectinload

from suriefing.shared.config import settings
from suriefing.shared.enums import Category, PostSort
from suriefing.api.services import relevance
from suriefing.shared.models import Channel, Post, PostActivity, PostBookmark, PostRead, UserProfile
from suriefing.shared.time_utils import today_kst, utcnow

MAX_CANDIDATES = 500  # 중요도순은 파이썬에서 점수를 매기므로, 최신 N건 안에서만 정렬한다


def unread_condition(user_id: int):
    """'읽지 않은 공지': 최근 UNREAD_DAYS 안에 올라왔고 이 사용자가 아직 열어보지 않은 글"""
    read = select(PostRead.post_id).where(PostRead.user_id == user_id)
    return Post.posted_at >= utcnow() - timedelta(days=settings.unread_days), Post.id.not_in(read)


def facility_post_ids(db: Session) -> set[int]:
    """건물/시설물 공지의 id: 카테고리가 시설·안전이거나 활동에 정전·단수·인터넷·공사 소식이 있는 공지(relevance.is_facility_post 와 같은 기준)."""
    kinds = [k.value for k in relevance.FACILITY_ALERT_KINDS]
    by_activity = select(PostActivity.post_id).where(PostActivity.alert_kind.in_(kinds))
    return set(db.scalars(select(Post.id).where(or_(Post.category == Category.FACILITY.value, Post.id.in_(by_activity)))))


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
    affiliations: list[str] | None = None, grades: list[int] | None = None,
) -> tuple[list[Post], int]:
    """bookmarked_by: 이 사용자가 별표로 저장한 공지만. important: 긴급·필수만.
    for_me: 내 정보와 맞는 공지(matches_me)만. 대상이 전체인 공지는 빠지지만 건물/시설물 공지는 대상이 전체여도 함께 보인다. affiliations(+grades): 고른 대상자(교직원·대학원생·재학생 학년) 중 하나라도 해당하는 공지만.
    두 필터는 대상 판정이 파이썬이라 조건에 맞는 전체 공지를 읽어 거른다(본문은 읽지 않는다)."""
    stmt = _filtered(channel, q, building_id, unread_for, important, bookmarked_by)
    if for_me or affiliations or grades:
        facility = facility_post_ids(db) if for_me else set()

        def keep(p: Post) -> bool:
            return (not for_me or relevance.is_for_me(profile, p.target, p.id in facility)) and \
                   (not (affiliations or grades) or relevance.audiences_match(p.target, affiliations or [], grades))
        return _list_filtered(db, stmt, keep, profile, sort, page, size)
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


def _list_filtered(db: Session, stmt, keep, profile: UserProfile | None, sort: PostSort, page: int, size: int) -> tuple[list[Post], int]:
    """조건에 맞는 전체 공지(본문 제외)를 읽어 파이썬으로 거르고 정렬한 뒤, 이번 쪽의 공지만 건물까지 다시 읽는다."""
    today = today_kst()
    if sort == PostSort.DEADLINE:
        stmt = stmt.where(Post.deadline >= today).order_by(Post.deadline, Post.posted_at.desc())
    else:
        stmt = stmt.order_by(Post.posted_at.desc(), Post.id.desc())
    posts = [p for p in db.scalars(stmt.options(defer(Post.content), contains_eager(Post.channel))) if keep(p)]
    if sort == PostSort.IMPORTANCE:
        posts.sort(key=lambda p: (relevance.score(p, profile, today), p.posted_at), reverse=True)
    offset = (page - 1) * size
    ids = [p.id for p in posts[offset:offset + size]]
    loaded = {p.id: p for p in db.scalars(select(Post).where(Post.id.in_(ids)).options(selectinload(Post.channel), selectinload(Post.buildings)))}
    return [loaded[i] for i in ids], len(posts)
