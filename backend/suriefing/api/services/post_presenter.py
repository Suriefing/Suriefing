"""Post(DB) → PostOut/PostDetailOut 변환."""
from datetime import timezone

from suriefing.api.schemas.post import BuildingRef, ChannelOut, PostDetailOut, PostOut
from suriefing.api.services.relevance import target_matches
from suriefing.shared.config import settings
from suriefing.shared.models import Post, UserProfile
from suriefing.shared.schemas.ingest import Target
from suriefing.shared.time_utils import d_day, is_recent, today_kst


def _base(post: Post, profile: UserProfile | None, saved_ids: set[int] | None) -> dict:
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
        saved=(post.id in saved_ids) if saved_ids is not None else None,
    )


def to_post_out(post: Post, profile: UserProfile | None = None, saved_ids: set[int] | None = None) -> PostOut:
    return PostOut(**_base(post, profile, saved_ids))


def to_post_detail(post: Post, profile: UserProfile | None = None, saved_ids: set[int] | None = None) -> PostDetailOut:
    return PostDetailOut(**_base(post, profile, saved_ids), content=post.content, author=post.author, target=Target(**(post.target or {})))
