"""홈 화면 브리핑 조립."""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from suriefing.api.schemas.home import HomeOut, TopDeadlineOut
from suriefing.api.services import cafeteria, relevance, schedule
from suriefing.api.services.post_query import facility_post_ids, unread_condition
from suriefing.shared.config import settings
from suriefing.shared.models import Channel, Post, User
from suriefing.shared.time_utils import d_day, today_kst, utcnow


def build_home(db: Session, user: User | None) -> HomeOut:
    today = today_kst()
    now, hours = utcnow(), settings.new_post_hours
    new_count = db.scalar(select(func.count()).select_from(Post).where(
        Post.created_at >= now - timedelta(hours=hours), Post.posted_at >= now - timedelta(hours=hours + 24))) or 0
    unread_count = None
    if user:
        # 읽지 않은 공지 중 내 정보와 맞는(맞춤) 것만 센다(건물/시설물 공지는 대상이 전체여도 포함). GET /posts?unread=true&for_me=true 의 total 과 같다
        rows = db.execute(select(Post.id, Post.target).join(Channel).where(Channel.is_active.is_(True), *unread_condition(user.id))).all()
        facility = facility_post_ids(db)
        unread_count = sum(1 for pid, t in rows if relevance.is_for_me(user.profile, t, pid in facility))
    week_end = today + timedelta(days=settings.deadline_soon_days - 1)
    deadline_posts = db.scalars(select(Post).where(Post.deadline >= today, Post.deadline <= week_end)
                                .order_by(Post.deadline, Post.id)).all()
    top = deadline_posts[0] if deadline_posts else None
    return HomeOut(
        date=today,
        nickname=user.nickname if user else None,
        new_count=new_count,
        unread_count=unread_count,
        deadline_week_count=len(deadline_posts),
        top_deadline=TopDeadlineOut(post_id=top.id, title=top.title, d_day=d_day(top.deadline, today)) if top else None,
        upcoming_events=schedule.upcoming(db, user, limit=4),
        today_meals=cafeteria.day_menu(db, today).cafeterias,
    )
