"""일정 화면: 월간 달력, 다가오는 일정 (내가 담은 일정 + 학사일정)."""
import calendar
from datetime import date, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from suriefing.api.schemas.schedule import EventOut
from suriefing.shared.models import AcademicEvent, User, UserEvent
from suriefing.shared.time_utils import d_day, today_kst


def mine_event(e: UserEvent, today: date) -> EventOut:
    return EventOut(id=e.id, kind='mine', title=e.title, start_date=e.start_date, end_date=e.end_date,
                    d_day=d_day(e.start_date, today), post_id=e.post_id, memo=e.memo)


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
        out += [mine_event(e, today) for e in db.scalars(mine)]
    return sorted(out, key=lambda e: (e.start_date, e.kind != 'mine', e.title))


def month_events(db: Session, user: User | None, year: int, month: int) -> list[EventOut]:
    last = calendar.monthrange(year, month)[1]
    return events_between(db, user, date(year, month, 1), date(year, month, last))


def upcoming(db: Session, user: User | None, limit: int = 4, days: int = 120) -> list[EventOut]:
    """오늘 이후 시작하는 일정을 가까운 순으로."""
    today = today_kst()
    items = [e for e in events_between(db, user, today, today + timedelta(days=days)) if e.start_date >= today]
    return items[:limit]
