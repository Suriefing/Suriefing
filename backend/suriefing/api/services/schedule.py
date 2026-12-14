"""일정 화면: 월간 달력, 다가오는 일정 (내가 담은 일정 + 학사일정)."""
import calendar
from datetime import date, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from suriefing.api.schemas.post import BuildingRef
from suriefing.api.schemas.schedule import EventOut
from suriefing.shared.models import AcademicEvent, User, UserEvent
from suriefing.shared.time_utils import d_day, today_kst


def is_activity_event(e: UserEvent) -> bool:
    return e.apply_start is not None or e.apply_end is not None or e.activity_start is not None


def _day(value) -> date | None:
    return date.fromisoformat(value) if isinstance(value, str) else value


def mine_entries(e: UserEvent, today: date) -> list[EventOut]:
    """담은 일정 하나를 달력에 그릴 줄들로 펼친다. 활동 일정은 신청 기간 한 줄, 활동 기간은 세부 일정마다 한 줄(없으면 한 줄).
    모두 같은 id라서, 한 줄만 지울 때는 phase(apply|activity)로 구분한다. 직접 담은 일정은 한 줄."""
    base = dict(id=e.id, kind='mine', post_id=e.post_id, memo=e.memo, activity_id=e.activity_id, alert_kind=e.alert_kind)
    if not is_activity_event(e):
        return [EventOut(**base, title=e.title, start_date=e.start_date, end_date=e.end_date, d_day=d_day(e.start_date, today))]
    out: list[EventOut] = []
    if e.apply_start or e.apply_end:
        start = e.apply_start or e.apply_end
        out.append(EventOut(**base, phase='apply', title=f'{e.title} 신청', start_date=start, end_date=e.apply_end if e.apply_end != start else None,
                            d_day=d_day(e.apply_end or start, today), start_time=e.apply_start_time if e.apply_start else None,
                            end_time=e.apply_end_time))
    if e.sessions:
        for x in e.sessions:
            start = _day(x['start_date'])
            out.append(EventOut(**base, phase='activity', title=e.title, start_date=start, end_date=_day(x.get('end_date')), d_day=d_day(start, today),
                                start_time=x.get('start_time'), end_time=x.get('end_time'), location=x.get('location'),
                                campus_wide=bool(x.get('campus_wide')), buildings=[BuildingRef(**b) for b in x.get('buildings', [])]))
    elif e.activity_start:
        out.append(EventOut(**base, phase='activity', title=e.title, start_date=e.activity_start, end_date=e.activity_end,
                            d_day=d_day(e.activity_start, today), start_time=e.start_time, end_time=e.end_time, location=e.location))
    return out


def mine_event(e: UserEvent, today: date) -> EventOut:
    """POST /me/events 응답용 대표 한 줄."""
    return mine_entries(e, today)[0]


def _academic(e: AcademicEvent, today: date) -> EventOut:
    return EventOut(id=e.id, kind='academic', title=e.title, start_date=e.start_date, end_date=e.end_date, d_day=d_day(e.start_date, today))


def events_between(db: Session, user: User | None, start: date, end: date) -> list[EventOut]:
    """[start, end]와 기간이 겹치는 일정."""
    today = today_kst()
    out: list[EventOut] = []
    ac = select(AcademicEvent).where(AcademicEvent.start_date <= end,
                                     or_(AcademicEvent.end_date >= start, (AcademicEvent.end_date.is_(None)) & (AcademicEvent.start_date >= start)))
    out += [_academic(e, today) for e in db.scalars(ac)]
    if user:
        mine = select(UserEvent).where(UserEvent.user_id == user.id, UserEvent.start_date <= end,
                                       or_(UserEvent.end_date >= start, (UserEvent.end_date.is_(None)) & (UserEvent.start_date >= start)))
        for e in db.scalars(mine):
            out += [x for x in mine_entries(e, today) if x.start_date <= end and (x.end_date or x.start_date) >= start]
    return sorted(out, key=lambda e: (e.start_date, e.kind != 'mine', e.title))


def month_events(db: Session, user: User | None, year: int, month: int) -> list[EventOut]:
    last = calendar.monthrange(year, month)[1]
    return events_between(db, user, date(year, month, 1), date(year, month, last))


def upcoming(db: Session, user: User | None, limit: int = 4, days: int = 120) -> list[EventOut]:
    """오늘 이후 시작하는 일정을 가까운 순으로."""
    today = today_kst()
    items = [e for e in events_between(db, user, today, today + timedelta(days=days)) if e.start_date >= today]
    return items[:limit]
