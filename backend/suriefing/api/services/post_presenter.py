"""Post(DB) → PostOut/PostDetailOut 변환."""
from dataclasses import dataclass, field
from datetime import timezone

from suriefing.api.schemas.post import ActivityOut, BuildingRef, ChannelOut, PostDetailOut, PostOut, SessionOut
from suriefing.api.services.relevance import target_matches
from suriefing.shared.config import settings
from suriefing.shared.models import Post, PostActivity, UserProfile
from suriefing.shared.schemas.ingest import Target
from suriefing.shared.time_utils import d_day, is_recent, today_kst


@dataclass
class UserPostState:
    """로그인 사용자의 공지별 상태: 담은 일정(공지 id → 일정 id)과 읽은 공지 id."""
    saved: dict[int, int] = field(default_factory=dict)
    saved_activities: dict[int, int] = field(default_factory=dict)   # 활동 id → 일정 id
    read: set[int] = field(default_factory=set)
    bookmarked: set[int] = field(default_factory=set)               # 별표로 저장한 공지 id


def _base(post: Post, profile: UserProfile | None, state: UserPostState | None) -> dict:
    today = today_kst()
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
        saved=(post.id in state.saved) if state else None,
        saved_event_id=state.saved.get(post.id) if state else None,
        is_read=(post.id in state.read) if state else None,
        bookmarked=(post.id in state.bookmarked) if state else None,
    )


def to_post_out(post: Post, profile: UserProfile | None = None, state: UserPostState | None = None) -> PostOut:
    return PostOut(**_base(post, profile, state))


def _activity(a: PostActivity, state: UserPostState | None) -> ActivityOut:
    sessions = [SessionOut(start_date=x.start_date, end_date=x.end_date, start_time=x.start_time, end_time=x.end_time, location=x.location,
                           campus_wide=x.campus_wide, buildings=[BuildingRef(id=b.id, name=b.name) for b in x.buildings]) for x in a.sessions]
    return ActivityOut(id=a.id, title=a.title, start_date=a.start_date, end_date=a.end_date,
                       start_time=a.start_time, end_time=a.end_time, location=a.location, alert_kind=a.alert_kind, sessions=sessions,
                       buildings=[BuildingRef(id=b.id, name=b.name) for b in a.buildings],
                       saved=(a.id in state.saved_activities) if state else None, saved_event_id=state.saved_activities.get(a.id) if state else None)


def to_post_detail(post: Post, profile: UserProfile | None = None, state: UserPostState | None = None) -> PostDetailOut:
    return PostDetailOut(**_base(post, profile, state), content=post.content, author=post.author, target=Target(**(post.target or {})),
                          activities=[_activity(a, state) for a in post.activities])
