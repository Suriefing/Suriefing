"""크롤러가 보낸 공지를 DB에 반영한다(신규/기존 판별, 분석 결과 저장).

같은 글이 여러 게시판에 올라오면(제목·게시일이 같고, 작성자가 같거나 한쪽이 통합공지) 하나만 둔다. 통합공지(notice_main)와 구체적인 게시판(취업·장학·대학원·기숙사·도서관·DS&ML)에
같이 올라오면 구체적인 게시판 글을 남기고(통합공지는 작성자 표기가 부서마다 달라 작성자는 보지 않는다), 구체적인 게시판끼리 겹치면 작성자가 같을 때 먼저 들어온 글을 남긴다.
"""
import re
from datetime import datetime, time, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from suriefing.api.services.building_linker import link_buildings, resolve_buildings
from suriefing.shared.logger import getLogger
from suriefing.shared.models import (Building, Channel, NotificationLog, Post, PostActivity, PostActivitySession, PostBookmark, PostRead,
                                     UserEvent)
from suriefing.shared.schemas.ingest import FilterNewIn, PostIn
from suriefing.shared.time_utils import KST, to_utc_naive, utc_to_kst_date, utcnow

logger = getLogger(__name__)


GENERAL_CHANNELS = {'notice_main'}   # 여러 게시판의 글이 함께 올라오는 통합 게시판. 같은 글이 구체적인 게시판에도 있으면 그쪽을 남긴다


def _norm(text: str | None) -> str:
    """표기 차이를 무시하고 비교하려고 글자·숫자만 남긴다('DS&ML센터'='DSML센터', 공백·기호·대소문자 무시)."""
    return re.sub(r'[\W_]+', '', text or '').casefold()


def _same_post(a_title: str | None, a_author: str | None, b_title: str | None, b_author: str | None, one_is_general: bool = False) -> bool:
    """같은 글인가. 제목이 같아야 하고, 작성자가 같거나(표기 차이 무시) 두 글 중 하나만 통합공지면 작성자는 보지 않는다
    (통합공지에는 '창업지원단'·'학생지원팀'처럼 게시판 담당과 다른 작성자 표기로 올라온다)."""
    return _norm(a_title) == _norm(b_title) and _norm(a_title) != '' and (one_is_general or _norm(a_author) == _norm(b_author))


def _duplicates(db: Session, channel_key: str, title: str | None, posted_at: datetime | None, author: str | None) -> list[Post]:
    """다른 게시판에 이미 있는 같은 글(제목·작성자가 표기 차이를 무시하고 같고 게시일(KST)이 같음). 제목이나 게시 시각을 모르면 찾지 않는다."""
    if not title or posted_at is None:
        return []
    utc = to_utc_naive(posted_at)
    start = to_utc_naive(datetime.combine(utc_to_kst_date(utc), time.min, tzinfo=KST))
    day = db.scalars(select(Post).join(Channel, Post.channel_id == Channel.id)
                     .where(Channel.key != channel_key, Post.posted_at >= start, Post.posted_at < start + timedelta(days=1)))
    return [p for p in day if _same_post(p.title, p.author, title, author, (channel_key in GENERAL_CHANNELS) != (p.channel.key in GENERAL_CHANNELS))]


def _keeps_existing(channel_key: str, dups: list[Post]) -> bool:
    """이미 있는 글을 남기고 새 글은 저장하지 않는가. 새 글이 통합공지이거나, 이미 구체적인 게시판에 있으면 그렇다."""
    return bool(dups) and (channel_key in GENERAL_CHANNELS or any(d.channel.key not in GENERAL_CHANNELS for d in dups))


def find_new(db: Session, body: FilterNewIn) -> list:
    """이미 DB에 있는 글을 제외한 키 목록 (크롤러가 불필요한 상세 조회/AI 분석을 건너뛰도록).
    다른 게시판에 같은 글이 있어 남기지 않을 글도 제외한다."""
    existing = set(db.execute(select(Channel.key, Post.external_id).join(Channel, Post.channel_id == Channel.id)
                              .where(Post.external_id.in_([i.external_id for i in body.items]))).all())
    new = [i for i in body.items if (i.channel_key, i.external_id) not in existing]
    return [i for i in new if not _keeps_existing(i.channel_key, _duplicates(db, i.channel_key, i.title, i.posted_at, i.author))]


def _replace(db: Session, old: Post, new: Post) -> None:
    """통합공지의 중복 글(old)을 지우고 구체적인 게시판 글(new)이 이어받는다: 읽음·별표·담은 일정의 공지 연결·알림 이력(같은 글을 두 번 알리지 않도록)."""
    for model in (PostRead, PostBookmark):
        users = {u for (u,) in db.execute(select(model.user_id).where(model.post_id == new.id))}
        db.execute(update(model).where(model.post_id == old.id, model.user_id.not_in(users)).values(post_id=new.id))
    db.execute(update(UserEvent).where(UserEvent.post_id == old.id).values(post_id=new.id))
    db.execute(update(NotificationLog).where(NotificationLog.dedup_key == f'post:{old.id}:new').values(dedup_key=f'post:{new.id}:new'))
    db.flush()
    db.delete(old)
    logger.info('중복 공지 정리: [%s] #%d 를 지우고 [%s] #%d 로 대체 (%s)', old.channel.key, old.id, new.channel.key, new.id, new.title[:40])


def _sync_activities(db: Session, post: Post, items: list) -> None:
    """활동 목록을 순서대로 맞춘다. 기존 행은 제자리에서 갱신해(id 유지) 사용자가 담은 일정과의 연결이 끊기지 않게 한다.
    세부 일정은 통째로 다시 만든다(건물 이름은 건물 목록과 연결)."""
    current = list(post.activities)
    buildings = list(db.scalars(select(Building))) if any(i.sessions or i.buildings for i in items) else []
    for i, item in enumerate(items):
        row = current[i] if i < len(current) else PostActivity()
        for k, v in item.model_dump(exclude={'sessions', 'buildings'}).items():
            setattr(row, k, v)
        row.buildings = resolve_buildings(buildings, item.buildings)
        row.sort_order = i
        row.sessions = [PostActivitySession(
            sort_order=n, start_date=x.start_date, end_date=x.end_date, start_time=x.start_time, end_time=x.end_time,
            location=x.location, campus_wide=x.campus_wide, label=x.label, buildings=resolve_buildings(buildings, x.buildings)) for n, x in enumerate(item.sessions)]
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
    dups = _duplicates(db, data.channel_key, data.title, data.posted_at, data.author) if created else []
    if created and _keeps_existing(data.channel_key, dups):     # 다른 게시판에 이미 같은 글이 있다: 새로 만들지 않는다
        logger.info('중복 공지 건너뜀: [%s] %s (이미 [%s] #%d)', data.channel_key, data.title[:40], dups[0].channel.key, dups[0].id)
        return dups[0], False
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
    for old in dups:                                             # 구체적인 게시판 글이 들어오면 통합공지의 같은 글을 대신한다
        _replace(db, old, post)
    if data.analysis or created:    # 분석 없이 원문만 고쳐 저장할 때는 기존 건물 연결을 유지한다
        link_buildings(db, post, data.analysis.buildings if data.analysis else None)
    db.commit()
    if created:
        logger.info('새 공지 저장: [%s] %s (중요도=%s, 마감=%s)', data.channel_key, data.title, post.importance, post.deadline)
    return post, created


def dedupe_existing(db: Session, apply: bool = False) -> list[dict]:
    """이미 저장된 중복 글(다른 게시판의 같은 제목·게시일·작성자)을 찾아 정리한다. apply=False 면 대상만 돌려주고 DB 는 건드리지 않는다.
    남기는 글: 구체적인 게시판 글(여럿이면 가장 먼저 들어온 것). 지우는 글의 읽음·별표·담은 일정 연결·알림 이력은 남기는 글이 이어받는다."""
    groups: dict[tuple, list[Post]] = {}
    for p in db.scalars(select(Post).join(Channel, Post.channel_id == Channel.id).order_by(Post.id)):
        groups.setdefault((_norm(p.title), utc_to_kst_date(p.posted_at)), []).append(p)
    out = []

    def remove(old: Post, keep: Post) -> None:
        out.append(dict(title=keep.title, keep=dict(id=keep.id, channel=keep.channel.key), remove=dict(id=old.id, channel=old.channel.key)))
        if apply:
            _replace(db, old, keep)

    for posts in groups.values():
        if len({p.channel_id for p in posts}) < 2:
            continue                                   # 한 게시판 안의 같은 제목은 중복으로 보지 않는다
        specific = [p for p in posts if p.channel.key not in GENERAL_CHANNELS]
        general = [p for p in posts if p.channel.key in GENERAL_CHANNELS]
        by_author: dict[str, list[Post]] = {}
        for p in specific:                             # 구체적인 게시판끼리: 작성자가 같으면 먼저 들어온 글 하나만 남긴다
            by_author.setdefault(_norm(p.author), []).append(p)
        kept = []
        for same in by_author.values():
            kept.append(same[0])
            for old in same[1:]:
                if old.channel_id != same[0].channel_id:
                    remove(old, same[0])
        for g in general:                              # 통합공지 글: 구체적인 게시판에 같은 글이 있으면(작성자가 달라도) 그 글이 이어받는다
            keep = next((k for k in kept if _norm(k.author) == _norm(g.author)), kept[0] if kept else None)
            if keep is not None:
                remove(g, keep)
    if apply:
        db.commit()
    return out
