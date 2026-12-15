"""푸시 알림 대상 선정 + 발송 (새 공지 / 마감 임박 일정)."""
import hashlib
from datetime import timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from suriefing.api.services import building_service, push_sender
from suriefing.api.services.relevance import target_matches
from suriefing.shared.config import settings
from suriefing.shared.database import SessionLocal
from suriefing.shared.enums import IMPORTANCE_WEIGHT, Importance
from suriefing.shared.logger import getLogger
from suriefing.shared.models import Building, NotificationLog, Post, PushSubscription, User, UserBuilding, UserEvent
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


# tag 는 알림마다 다르게 준다: 같은 tag 면 새 알림이 이전 알림을 지우고 대체하므로, 쌓이게 하려면 겹치지 않아야 한다.
# 같은 앱의 알림이 여러 개면 갤럭시(One UI)·안드로이드가 알아서 한 묶음으로 접어 보여 준다.
SUMMARY_TITLES = 3            # 묶음 알림 내용에 제목을 보여 줄 글 수


def _wanted(db: Session, user: User, post: Post, min_weight: int) -> bool:
    """이 사용자에게 이 글의 알림이 해당하는가(중요도/팔로우 건물 + 대상 조건). 중복 발송 여부는 보지 않는다."""
    important = IMPORTANCE_WEIGHT[Importance(post.importance)] >= min_weight
    building_ids = {b.id for b in post.buildings}
    followed = bool(building_ids) and db.scalar(
        select(UserBuilding.building_id).where(UserBuilding.user_id == user.id, UserBuilding.building_id.in_(building_ids))
    ) is not None
    return (important or followed) and target_matches(user.profile, post.target)


def notify_new_posts() -> dict:
    """새 공지 알림. 크롤링이 끝난 뒤 한 번 호출한다(BackgroundTasks 에서 실행되므로 자기 세션을 연다).
    사용자별로 아직 알리지 않은 최근 글을 모아, 1건이면 그 글을, 2건 이상이면 '오늘 n개의 공지가 새로 등록됐어요' 한 통으로 보낸다."""
    min_weight = IMPORTANCE_WEIGHT[Importance(settings.push_min_importance)]
    sent_users = total = 0
    with SessionLocal() as db:
        posts = db.scalars(select(Post).where(Post.posted_at >= utcnow() - timedelta(hours=settings.push_max_age_hours))
                           .order_by(Post.posted_at)).all()
        if not posts:
            return {'users': 0, 'posts': 0}
        for user in db.scalars(select(User).where(User.settings.has(notify_enabled=True))).all():
            done = set(db.scalars(select(NotificationLog.dedup_key).where(
                NotificationLog.user_id == user.id, NotificationLog.dedup_key.in_([f'post:{p.id}:new' for p in posts]))))
            todo = [p for p in posts if f'post:{p.id}:new' not in done and _wanted(db, user, p, min_weight)]
            if not todo:
                continue
            for p in todo:
                db.add(NotificationLog(user_id=user.id, dedup_key=f'post:{p.id}:new', title=p.title))
            db.commit()
            total += len(todo)
            if len(todo) == 1:
                post = todo[0]
                label = {'urgent': '[긴급] ', 'required': '[필수] '}.get(post.importance, '')
                payload = dict(title=f'{label}{post.title}', body=post.summary or post.channel.name, url=f'/notices/{post.id}')
            else:
                top = sorted(todo, key=lambda p: (-IMPORTANCE_WEIGHT[Importance(p.importance)], -p.posted_at.timestamp()))
                titles = ' · '.join(p.title for p in top[:SUMMARY_TITLES])
                rest = f' 외 {len(top) - SUMMARY_TITLES}건' if len(top) > SUMMARY_TITLES else ''
                payload = dict(title=f'오늘 {len(todo)}개의 공지가 새로 등록됐어요', body=f'{titles}{rest}', url='/notices')
            if _send_to_user(db, user, tag=f'new-posts-{int(utcnow().timestamp())}', **payload):
                sent_users += 1
    logger.info('새 공지 알림 완료: 발송 사용자=%d명, 대상 글 %d건', sent_users, total)
    return {'users': sent_users, 'posts': total}


ALERT_KIND_LABEL = {'power': '정전', 'water': '단수', 'network': '인터넷 장애', 'construction': '공사'}   # 팔로우한 건물에서 알림을 보내는 소식 종류
ALERT_NOTIFY_DAYS = 7    # 시작까지 이 기간 안으로 들어오거나 이미 진행 중인 소식만 알린다(한 달 뒤 소식을 미리 알리지 않는다)
_WEEKDAY = '월화수목금토일'


def _alert_period(a) -> str:
    def fmt(d, t):
        return f'{d.month}/{d.day}({_WEEKDAY[d.weekday()]})' + (f' {t}' if t else '')
    end = f' ~ {fmt(a.end_date, a.end_time)}' if a.end_date and a.end_date != a.start_date else (f' ~ {a.end_time}' if a.end_time else '')
    return fmt(a.start_date, a.start_time) + end


def _alert_key(building_id: int, a) -> str:
    return f'alert:{building_id}:{a.post_id or 0}:{a.kind}:{a.start_date:%y%m%d}:{hashlib.md5(a.activity_title.encode()).hexdigest()[:6]}'


def notify_building_alerts() -> dict:
    """내가 팔로우한 건물의 정전·단수·공사 알림. 크롤링이 끝난 뒤 호출한다.
    진행 중이거나 ALERT_NOTIFY_DAYS 일 안에 시작하는 소식을 사용자별로 한 번만 알리고, 여러 건이면 한 통으로 묶는다."""
    today = today_kst()
    soon = today + timedelta(days=ALERT_NOTIFY_DAYS)
    sent_users = total = 0
    with SessionLocal() as db:
        by_building, _campus = building_service.collect_alerts(db)
        wanted = {bid: [a for a in alerts if a.kind in ALERT_KIND_LABEL and a.start_date <= soon] for bid, alerts in by_building.items()}
        wanted = {bid: alerts for bid, alerts in wanted.items() if alerts}
        if not wanted:
            return {'users': 0, 'alerts': 0}
        names = dict(db.execute(select(Building.id, Building.name).where(Building.id.in_(wanted))).all())
        users = db.scalars(select(User).where(User.settings.has(notify_enabled=True), User.id.in_(select(UserBuilding.user_id)))).all()
        for user in users:
            followed = set(db.scalars(select(UserBuilding.building_id).where(UserBuilding.user_id == user.id))) & set(wanted)
            candidates = [(bid, a) for bid in sorted(followed) for a in wanted[bid]]
            done = set(db.scalars(select(NotificationLog.dedup_key).where(
                NotificationLog.user_id == user.id, NotificationLog.dedup_key.in_([_alert_key(b, a) for b, a in candidates]))))
            todo = [(b, a) for b, a in candidates if _alert_key(b, a) not in done]
            if not todo:
                continue
            for b, a in todo:
                db.add(NotificationLog(user_id=user.id, dedup_key=_alert_key(b, a), title=f'{names[b]} {a.activity_title}'[:300]))
            db.commit()
            total += len(todo)
            tag = f'building-alerts-{int(utcnow().timestamp())}'
            if len(todo) == 1:
                b, a = todo[0]
                payload = dict(title=f'[{ALERT_KIND_LABEL[a.kind]}] {names[b]}', body=f'{_alert_period(a)} · {a.activity_title}',
                               url=f'/notices/{a.post_id}' if a.post_id else '/map')
            else:
                heads = ' · '.join(f'{names[b]} {ALERT_KIND_LABEL[a.kind]}' for b, a in todo[:SUMMARY_TITLES])
                rest = f' 외 {len(todo) - SUMMARY_TITLES}건' if len(todo) > SUMMARY_TITLES else ''
                payload = dict(title=f'내가 팔로우한 건물 소식 {len(todo)}건', body=f'{heads}{rest}', url='/map')
            if _send_to_user(db, user, tag=tag, **payload):
                sent_users += 1
    logger.info('건물 소식 알림 완료: 발송 사용자=%d명, 소식 %d건', sent_users, total)
    return {'users': sent_users, 'alerts': total}


def run_crawl_notifications() -> dict:
    """크롤링이 끝난 뒤 한 번 호출: 새 공지 알림 + 팔로우한 건물 소식 알림."""
    return {'new_posts': notify_new_posts(), 'building_alerts': notify_building_alerts()}


def _reminder_targets(ev: UserEvent, day) -> list[tuple[str, str]]:
    """이 일정에서 `day`에 해당하는 알림 (dedup 키 조각, 종류: ''=일반 일정 / apply=신청 마감 / act=활동 시작)."""
    if ev.activity_id is None and ev.apply_end is None and ev.activity_start is None:
        return [('', '')] if ev.start_date == day else []
    out = []
    if ev.apply_end == day:
        out.append((':apply', 'apply'))
    if ev.activity_start == day:
        out.append((':act', 'act'))
    return out


def _reminder_body(kind: str, n: int, time_: str | None) -> str:
    """D-n 알림 내용. n=0 은 당일."""
    at = f' ({time_})' if time_ else ''
    when = f'{n}일 전' if n else '오늘'
    if kind == 'apply':
        return f'내 일정에 담은 일정의 신청 마감{at}까지 {n}일 남았어요.' if n else f'내 일정에 담은 일정의 신청 마감일이에요{at}.'
    if kind == 'act':
        return f'내 일정에 담은 일정이 시작되기 {when}이에요{at}.' if n else f'내 일정에 담은 일정이 오늘 시작해요{at}.'
    return f'내 일정에 담은 일정이 시작되기 {when}이에요{at}.' if n else f'내 일정에 담은 일정이 오늘이에요{at}.'


def _followed_alert_keys(db: Session, user_id: int, by_building: dict) -> set[tuple]:
    """내가 팔로우한 건물의 정전·단수·공사 소식 (공지 id, 소식 이름). 이 소식은 건물 소식 알림으로 이미 알렸으므로 D-n 알림을 또 보내지 않는다."""
    ids = set(db.scalars(select(UserBuilding.building_id).where(UserBuilding.user_id == user_id)))
    return {(a.post_id, a.activity_title) for bid in ids for a in by_building.get(bid, []) if a.kind in ALERT_KIND_LABEL and a.post_id}


def run_reminders() -> dict:
    """담은 일정의 D-n(.env REMINDER_DAYS) 알림. 크롤러 러너가 매일 호출한다.
    내가 팔로우한 건물의 정전·단수·공사를 담은 일정은 건물 소식 알림으로 이미 알렸으므로 D-n 알림을 보내지 않는다."""
    today, sent, checked = today_kst(), 0, 0
    followed_keys: dict[int, set[tuple]] = {}
    with SessionLocal() as db:
        by_building, _campus = building_service.collect_alerts(db)
        for n in settings.reminder_day_list:
            target_day = today + timedelta(days=n)
            evs = db.scalars(select(UserEvent).where(or_(UserEvent.start_date == target_day, UserEvent.apply_end == target_day,
                                                         UserEvent.activity_start == target_day)))
            for ev in evs:
                user = db.get(User, ev.user_id)
                for key, kind in _reminder_targets(ev, target_day):
                    checked += 1
                    if not user or not user.settings.notify_enabled:
                        continue
                    if ev.alert_kind in ALERT_KIND_LABEL:
                        if user.id not in followed_keys:
                            followed_keys[user.id] = _followed_alert_keys(db, user.id, by_building)
                        if (ev.post_id, ev.title) in followed_keys[user.id]:
                            continue
                    time_ = {'apply': ev.apply_end_time, 'act': ev.start_time}.get(kind, ev.start_time)
                    if not _claim(db, user.id, f'event:{ev.id}{key}:D-{n}', ev.title):
                        continue
                    if _send_to_user(db, user, title=f'[{f"D-{n}" if n else "D-Day"}] {ev.title}', body=_reminder_body(kind, n, time_),
                                     url='/schedule', tag=f'dday-{ev.id}{key}-{n}'):
                        sent += 1
    logger.info('일정 알림 점검 완료: 대상 %d건, 발송 %d건', checked, sent)
    return {'checked': checked, 'sent': sent}
