"""푸시 알림 대상 선정 + 발송 (새 공지 / 마감 임박 일정)."""
from datetime import timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from suriefing.api.services import push_sender
from suriefing.api.services.relevance import target_matches
from suriefing.shared.config import settings
from suriefing.shared.database import SessionLocal
from suriefing.shared.enums import IMPORTANCE_WEIGHT, Importance
from suriefing.shared.logger import getLogger
from suriefing.shared.models import NotificationLog, Post, PushSubscription, User, UserBuilding, UserEvent
from suriefing.shared.time_utils import today_kst, utcnow

logger = getLogger(__name__)


def _claim(db: Session, user_id: int, dedup_key: str, title: str) -> bool:
    """중복 발송 방지. 처음이면 로그를 남기고 True."""
    if db.scalar(select(NotificationLog.id).where(NotificationLog.user_id == user_id, NotificationLog.dedup_key == dedup_key)):
        return False
    db.add(NotificationLog(user_id=user_id, dedup_key=dedup_key, title=title))
    db.commit()
    return True


def _send_to_user(db: Session, user: User, **payload) -> int:
    subs = db.scalars(select(PushSubscription).where(PushSubscription.user_id == user.id)).all()
    return sum(push_sender.send_to_subscription(db, s, **payload) for s in subs)


def notify_new_post(post_id: int) -> None:
    """새 공지 알림. BackgroundTasks에서 호출되므로 자기 세션을 연다."""
    with SessionLocal() as db:
        post = db.get(Post, post_id)
        if post is None or post.posted_at < utcnow() - timedelta(hours=settings.push_max_age_hours):
            return
        min_weight = IMPORTANCE_WEIGHT[Importance(settings.push_min_importance)]
        important = IMPORTANCE_WEIGHT[Importance(post.importance)] >= min_weight
        building_ids = {b.id for b in post.buildings}
        sent_users = 0
        users = db.scalars(select(User).where(User.settings.has(notify_enabled=True))).all()
        for user in users:
            followed = bool(building_ids) and db.scalar(
                select(UserBuilding.building_id).where(UserBuilding.user_id == user.id, UserBuilding.building_id.in_(building_ids))
            ) is not None
            if not (important or followed) or not target_matches(user.profile, post.target):
                continue
            if not _claim(db, user.id, f'post:{post.id}:new', post.title):
                continue
            label = {'urgent': '[긴급] ', 'required': '[필수] '}.get(post.importance, '')
            body = post.summary or post.channel.name
            if _send_to_user(db, user, title=f'{label}{post.title}', body=body, url=f'/posts/{post.id}', tag=f'post-{post.id}'):
                sent_users += 1
        logger.info('새 공지 알림 완료: post=%s, 발송 사용자=%d명', post.id, sent_users)


def _reminder_targets(ev: UserEvent, day) -> list[tuple[str, str]]:
    """이 일정에서 `day`에 해당하는 알림 (dedup 키 조각, 문구). 활동 일정은 신청 마감·활동 시작을 각각 본다."""
    if ev.activity_id is None and ev.apply_end is None and ev.activity_start is None:
        return [('', '')] if ev.start_date == day else []
    out = []
    if ev.apply_end == day:
        out.append((':apply', ' 신청 마감'))
    if ev.activity_start == day:
        out.append((':act', ' 활동'))
    return out


def run_reminders() -> dict:
    """담은 일정의 D-n(.env REMINDER_DAYS) 알림. 크롤러 러너가 매일 호출한다."""
    today, sent, checked = today_kst(), 0, 0
    with SessionLocal() as db:
        for n in settings.reminder_day_list:
            target_day = today + timedelta(days=n)
            evs = db.scalars(select(UserEvent).where(or_(UserEvent.start_date == target_day, UserEvent.apply_end == target_day,
                                                         UserEvent.activity_start == target_day)))
            for ev in evs:
                user = db.get(User, ev.user_id)
                for key, suffix in _reminder_targets(ev, target_day):
                    checked += 1
                    if not user or not user.settings.notify_enabled:
                        continue
                    label = '오늘' if n == 0 else f'D-{n}'
                    if not _claim(db, user.id, f'event:{ev.id}{key}:D-{n}', ev.title):
                        continue
                    if _send_to_user(db, user, title=f'{label} · {ev.title}{suffix}', body='내 일정에 담은 공지의 일정이 다가와요.',
                                     url=f'/posts/{ev.post_id}' if ev.post_id else '/schedule', tag=f'event-{ev.id}{key}'):
                        sent += 1
    logger.info('일정 알림 점검 완료: 대상 %d건, 발송 %d건', checked, sent)
    return {'checked': checked, 'sent': sent}
