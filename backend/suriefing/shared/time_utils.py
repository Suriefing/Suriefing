"""시간 규칙: DB의 datetime은 UTC(naive), 날짜(Date)와 'D-day'는 KST 기준."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from suriefing.shared.config import settings

KST = ZoneInfo(settings.timezone)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def today_kst() -> date:
    return datetime.now(KST).date()


def to_utc_naive(dt: datetime) -> datetime:
    """tz 정보가 없으면 KST로 간주해 UTC naive로 변환."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


def kst_midnight_utc(d: date) -> datetime:
    return to_utc_naive(datetime(d.year, d.month, d.day))


def utc_to_kst_date(dt: datetime) -> date:
    return dt.replace(tzinfo=timezone.utc).astimezone(KST).date()


def d_day(target: date | None, base: date | None = None) -> int | None:
    """오늘 기준 남은 일수(오늘=0, 지났으면 음수)."""
    if target is None:
        return None
    return (target - (base or today_kst())).days


def week_range(base: date | None = None) -> tuple[date, date]:
    """base가 속한 주(월~일)."""
    base = base or today_kst()
    start = base - timedelta(days=base.weekday())
    return start, start + timedelta(days=6)


def is_recent(posted_at: datetime, created_at: datetime, hours: int) -> bool:
    """'새 공지' 판단. 우리 DB에 최근 들어왔고(created_at), 게시일도 최근(posted_at)이어야 한다.
    게시일은 날짜만 있는 사이트가 많아 자정 기준이므로 하루 여유를 둔다."""
    now = utcnow()
    return created_at >= now - timedelta(hours=hours) and posted_at >= now - timedelta(hours=hours + 24)
