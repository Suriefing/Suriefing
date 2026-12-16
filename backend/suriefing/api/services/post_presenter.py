"""Post(DB) → PostOut/PostDetailOut 변환."""
from dataclasses import dataclass, field
from datetime import timezone

from suriefing.api.schemas.post import ActivityOut, BuildingRef, ChannelOut, PostDetailOut, PostOut, SessionOut
from suriefing.api.services.relevance import target_matches
from suriefing.shared.config import settings
from suriefing.shared.models import Post, PostActivity, UserProfile
from suriefing.shared.schemas.ingest import Target, activity_order
from suriefing.shared.time_utils import d_day, is_recent, today_kst


@dataclass
class UserPostState:
    """로그인 사용자의 공지별 상태: 담은 일정(공지 id → 일정 id)과 읽은 공지 id."""
    saved: dict[int, int] = field(default_factory=dict)   # 공지 id → 공지 단위로 담은 일정 id(활동 없이 담은 일정)
    saved_activities: dict[int, int] = field(default_factory=dict)   # 활동 id → 일정 id
    read: set[int] = field(default_factory=set)
    bookmarked: set[int] = field(default_factory=set)               # 별표로 저장한 공지 id


def schedule_activity(post: Post) -> PostActivity | None:
    """공지의 '일정 추가' 버튼이 담는 활동: 대표 활동(is_primary)이 있으면 그것, 없으면 날짜가 있는 활동이 정확히 하나일 때 그 활동.
    (활동이 하나뿐인 공지는 신청이 아니어도 공지 단위로 담을 수 있게 한다. 마감일은 대표 활동만 정하므로 이 경우 deadline 은 비어 있다.)
    활동이 둘 이상이고 대표 활동이 없으면(뉴스레터 등) None — 활동마다 담는다."""
    primary = next((a for a in post.activities if a.is_primary), None)
    if primary:
        return primary
    dated = [a for a in post.activities if a.start_date or a.end_date]
    return dated[0] if len(dated) == 1 else None


def _base(post: Post, profile: UserProfile | None, state: UserPostState | None) -> dict:
    today = today_kst()
    target_act = schedule_activity(post)
    saved_id = None
    if state:   # 공지의 '담음' = 공지 단위로 담은 일정, 또는 공지의 '일정 추가'가 담는 활동의 일정
        saved_id = state.saved.get(post.id) or (state.saved_activities.get(target_act.id) if target_act else None)
    return dict(
        id=post.id,
        channel=ChannelOut(key=post.channel.key, name=post.channel.name),
        title=post.title,
        summary=post.summary,
        category=post.category,
        importance=post.importance,
        posted_at=post.posted_at.replace(tzinfo=timezone.utc),
        deadline=post.deadline,
        d_day=d_day(post.deadline, today),
        url=post.url,
        is_new=is_recent(post.posted_at, post.created_at, settings.new_post_hours),
        is_pinned=post.is_pinned,
        has_attachment=post.has_attachment,
        buildings=[BuildingRef(id=b.id, name=b.name) for b in post.buildings],
        matches_me=target_matches(profile, post.target) if profile else None,
        schedule_activity_id=target_act.id if target_act else None,
        saved=saved_id is not None if state else None,
        saved_event_id=saved_id,
        is_read=(post.id in state.read) if state else None,
        bookmarked=(post.id in state.bookmarked) if state else None,
    )


def to_post_out(post: Post, profile: UserProfile | None = None, state: UserPostState | None = None) -> PostOut:
    return PostOut(**_base(post, profile, state))


def _activity(a: PostActivity, state: UserPostState | None) -> ActivityOut:
    sessions = [SessionOut(id=x.id, start_date=x.start_date, end_date=x.end_date, start_time=x.start_time, end_time=x.end_time, location=x.location,
                           campus_wide=x.campus_wide, label=x.label, buildings=[BuildingRef(id=b.id, name=b.name) for b in x.buildings]) for x in a.sessions]
    return ActivityOut(id=a.id, title=a.title, start_date=a.start_date, end_date=a.end_date,
                       start_time=a.start_time, end_time=a.end_time, location=a.location, alert_kind=a.alert_kind, is_primary=a.is_primary, sessions=sessions,
                       buildings=[BuildingRef(id=b.id, name=b.name) for b in a.buildings],
                       saved=(a.id in state.saved_activities) if state else None, saved_event_id=state.saved_activities.get(a.id) if state else None)


def to_post_detail(post: Post, profile: UserProfile | None = None, state: UserPostState | None = None) -> PostDetailOut:
    return PostDetailOut(**_base(post, profile, state), content=post.content, author=post.author, target=Target(**(post.target or {})),
                          activities=[_activity(a, state) for a in sorted(post.activities, key=activity_order)])   # 이미 저장된 공지도 날짜순
