"""크롤러가 보낸 공지를 DB에 반영한다(신규/기존 판별, 분석 결과 저장)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.services.building_linker import link_buildings, resolve_buildings
from suriefing.shared.logger import getLogger
from suriefing.shared.models import Building, Channel, Post, PostActivity, PostActivitySession
from suriefing.shared.schemas.ingest import FilterNewIn, PostIn
from suriefing.shared.time_utils import to_utc_naive, utcnow

logger = getLogger(__name__)


def find_new(db: Session, body: FilterNewIn) -> list:
    """이미 DB에 있는 글을 제외한 키 목록 (크롤러가 불필요한 상세 조회/AI 분석을 건너뛰도록)."""
    existing = set(db.execute(select(Channel.key, Post.external_id).join(Channel, Post.channel_id == Channel.id)
                              .where(Post.external_id.in_([i.external_id for i in body.items]))).all())
    return [i for i in body.items if (i.channel_key, i.external_id) not in existing]


def _sync_activities(db: Session, post: Post, items: list) -> None:
    """활동 목록을 순서대로 맞춘다. 기존 행은 제자리에서 갱신해(id 유지) 사용자가 담은 일정과의 연결이 끊기지 않게 한다.
    세부 일정은 통째로 다시 만든다(건물 이름은 건물 목록과 연결)."""
    current = list(post.activities)
    buildings = list(db.scalars(select(Building))) if any(i.sessions for i in items) else []
    for i, item in enumerate(items):
        row = current[i] if i < len(current) else PostActivity()
        for k, v in item.model_dump(exclude={'sessions'}).items():
            setattr(row, k, v)
        row.sort_order = i
        row.sessions = [PostActivitySession(
            sort_order=n, start_date=x.start_date, end_date=x.end_date, start_time=x.start_time, end_time=x.end_time,
            location=x.location, campus_wide=x.campus_wide, buildings=resolve_buildings(buildings, x.buildings)) for n, x in enumerate(item.sessions)]
        if i >= len(current):
            post.activities.append(row)
    for row in current[len(items):]:
        post.activities.remove(row)


def upsert_post(db: Session, data: PostIn) -> tuple[Post, bool]:
    """(게시글, 신규 여부). 원본 필드는 갱신하고, 분석 결과가 오면 덮어쓴다."""
    channel = db.scalar(select(Channel).where(Channel.key == data.channel_key))
    if channel is None:
        raise ValueError(f'알 수 없는 채널: {data.channel_key}')
    post = db.scalar(select(Post).where(Post.channel_id == channel.id, Post.external_id == data.external_id))
    created = post is None
    if created:
        post = Post(channel_id=channel.id, external_id=data.external_id, posted_at=to_utc_naive(data.posted_at))
        db.add(post)
    post.channel = channel
    post.title, post.url, post.author = data.title, data.url, data.author
    post.content, post.has_attachment, post.is_pinned = data.content or post.content or '', data.has_attachment, data.is_pinned
    if data.analysis:
        a = data.analysis
        post.category, post.importance, post.summary = a.category.value, a.importance.value, a.summary[:500] or None
        post.deadline, post.target = a.deadline, a.target.model_dump()
        post.analysis_model, post.analyzed_at = a.model, utcnow()
        _sync_activities(db, post, a.activities)
    db.flush()
    link_buildings(db, post)
    db.commit()
    if created:
        logger.info('새 공지 저장: [%s] %s (중요도=%s, 마감=%s)', data.channel_key, data.title, post.importance, post.deadline)
    return post, created
