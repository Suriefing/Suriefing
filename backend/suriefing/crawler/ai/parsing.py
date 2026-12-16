"""Claude 구조화 응답(AiResult) → Analysis. 형식(JSON·열거형)은 structured output 이 보장하므로 여기서는 값의 범위만 검증한다."""
import calendar
import re
from datetime import date, timedelta

from pydantic import BaseModel

from suriefing.crawler.ai.base import AnalysisInput
from suriefing.shared.enums import MAX_GRADE, Affiliation, AlertKind, Category, EnrollmentStatus, Importance
from suriefing.shared.schemas.ingest import ActivityIn, Analysis, SessionIn, Target


class AiTarget(BaseModel):
    """Claude 에게 요구하는 출력 스키마(structured output). 기본값 없이 모든 항목을 채우게 한다."""
    affiliations: list[Affiliation]
    statuses: list[EnrollmentStatus]
    grades: list[int]
    majors: list[str]
    dorm_only: bool
    international_only: bool
    shuttle_only: bool


class AiSession(BaseModel):
    """활동의 세부 일정 한 줄: 같은 활동이 날짜·시간·건물을 달리해 여러 번 있을 때의 회차 하나."""
    start_date: date | None
    end_date: date | None
    start_time: str | None
    end_time: str | None
    buildings: list[str]          # 공지에 적힌 건물 이름들
    campus_wide: bool             # 본교 전체이면 true (이때 buildings는 빈 목록)
    label: str | None             # 줄의 제목: 차수('1차', '2회차')나 줄마다 다른 이름. 건물·날짜만으로 구분되면 null


class AiActivity(BaseModel):
    """공지 안의 활동 하나 = 일정 하나(신청 기간·발표·행사 등). 공지에 적힌 값만 채우고 없으면 null."""
    title: str
    start_date: date | None
    end_date: date | None
    start_time: str | None
    end_time: str | None
    location: str | None
    alert_kind: AlertKind | None
    buildings: list[str]            # 이 활동과 관련된 건물(활동이 열리거나 영향받는 건물). 세부 일정(sessions)이 있으면 빈 목록
    sessions: list[AiSession]
    is_primary: bool                # 대표 활동(공지당 최대 1개): 한 가지 일을 단계로 나눈 공지의 신청 활동. 끝나는 날이 공지의 마감일이 된다


class AiResult(BaseModel):
    category: Category
    importance: Importance
    summary: str
    target: AiTarget
    buildings: list[str]            # 이 공지와 관련된 캠퍼스 건물(목록의 이름으로). 없으면 빈 목록
    activities: list[AiActivity]


MAX_BUILDINGS = 10
OPEN_BUILDINGS = {'중앙도서관', '기숙사'}                 # 개방(open) 소식은 도서관 열람실과 기숙사에만 쓴다
OPEN_WORDS = ('도서관', '열람실', '기숙사', '생활관')
OUTAGE_KINDS = {'power', 'water', 'network', 'construction'}   # 건물이 있어야 의미가 있는 시설 소식
MAX_ACTIVITY_BUILDINGS = 5
MAX_ACTIVITIES = 15   # 신청·발표·행사가 각각 활동이 되므로 넉넉하게
MAX_SESSIONS = 20
_TIME = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')


def _in_range(value: date | None, posted: date) -> date | None:
    """게시일 -30일 ~ +1년 범위 밖이면 연도 착각으로 보고 버린다(활동일은 게시일 이전일 수도 있어 느슨하게)."""
    if value is None:
        return None
    return value if posted - timedelta(days=30) <= value <= posted + timedelta(days=366) else None


def _time(value: str | None) -> str | None:
    value = (value or '').strip()
    return value if _TIME.match(value) else None


def _clean_end(start: date | None, end: date | None) -> date | None:
    return end if start and end and end > start else None   # 시작이 없거나 같은 날/앞서는 종료일은 의미 없음


def _clean(text: str | None, limit: int) -> str | None:
    return re.sub(r'\s+', ' ', text or '').strip()[:limit] or None


def _names(items: list[str]) -> list[str]:
    out: list[str] = []
    for n in items:
        n = _clean(n, 50)
        if n and n not in out:
            out.append(n)
    return out[:30]


def to_sessions(items: list[AiSession], posted: date) -> list[SessionIn]:
    """세부 일정 정리: 시작일이 없거나 범위 밖인 줄은 버린다. 건물이 없고 본교 전체도 아니면 장소 없는 일정으로 둔다."""
    out: list[SessionIn] = []
    for x in items:
        start = _in_range(x.start_date, posted)
        if start is None:
            continue
        names = [] if x.campus_wide else _names(x.buildings)
        start_time = _time(x.start_time)
        out.append(SessionIn(
            start_date=start, end_date=_clean_end(start, _in_range(x.end_date, posted)), start_time=start_time,
            end_time=_time(x.end_time) if start_time else None, buildings=names, campus_wide=x.campus_wide, label=_clean(x.label, 30),
            location='본교 전체' if x.campus_wide else (', '.join(names)[:200] or None)))
        if len(out) >= MAX_SESSIONS:
            break
    return out


def _open_allowed(a: AiActivity, title: str | None, location: str | None) -> bool:
    """개방(open)이 도서관·기숙사 소식인가: 활동·세부 일정의 건물이 도서관·기숙사이거나, 제목·장소에 도서관·열람실·기숙사가 나온다."""
    names = set(a.buildings) | {b for s in a.sessions for b in s.buildings}
    text = f'{title or ""} {location or ""}'
    return bool(names & OPEN_BUILDINGS) or any(w in text for w in OPEN_WORDS)


def to_activities(items: list[AiActivity], posted: date) -> list[ActivityIn]:
    """날짜가 하나도 없는 활동(일정으로 담을 수 없음)은 버리고, 값의 범위를 정리한다.
    세부 일정이 있으면 활동의 시작·종료일은 세부 일정에서 구하고 시각은 비운다(시각은 세부 일정마다 다르므로).
    날짜 하나가 마감일뿐이면 start_date 는 비우고 end_date·end_time 만 쓴다."""
    out: list[ActivityIn] = []
    for a in items:
        start, end = _in_range(a.start_date, posted), _in_range(a.end_date, posted)
        title = _clean(a.title, 100)
        sessions = to_sessions(a.sessions, posted)
        start_time, end_time, location = _time(a.start_time), _time(a.end_time), _clean(a.location, 100)
        alert_kind = a.alert_kind.value if a.alert_kind else None
        if alert_kind == 'open' and not _open_allowed(a, title, location):
            alert_kind = None                       # 집중개발실 사용처럼 도서관·기숙사가 아닌 곳은 개방이 아니다
        if alert_kind in OUTAGE_KINDS:
            # 정전·단수 같은 소식의 세부 일정은 영향받는 건물(또는 본교 전체)이 있어야 의미가 있다. 표에서 '단수가 안 되는 건물'을 빼고 나면 건물이 남지 않는 줄이 생긴다.
            sessions = [x for x in sessions if x.buildings or x.campus_wide]
            for x in sessions:
                x.label = None      # 시설 소식은 날짜·건물로 구분되므로 줄 제목을 붙이지 않는다
        if len(sessions) == 1 and not (sessions[0].buildings or sessions[0].campus_wide or alert_kind):
            # 건물·소식 정보가 없는 한 줄짜리 세부 일정은 활동 자체의 일정으로 합친다
            s0 = sessions[0]
            start, end, start_time, end_time, location = s0.start_date, s0.end_date, s0.start_time, s0.end_time, location or s0.location
            sessions = []
        if sessions:
            start = min(x.start_date for x in sessions)
            last = max(x.end_date or x.start_date for x in sessions)
            end = last if last > start else None
            start_time = end_time = None
        if not title or not (start or end):
            continue
        # 마감일만 있는 활동은 start_date 없이 end_date·end_time 만 쓴다
        out.append(ActivityIn(
            title=title, start_date=start, end_date=end if start is None else _clean_end(start, end), start_time=start_time if start else None,
            end_time=end_time, location=location, alert_kind=alert_kind,
            buildings=[] if sessions else _names(a.buildings)[:MAX_ACTIVITY_BUILDINGS], sessions=sessions, is_primary=a.is_primary))
        if len(out) >= MAX_ACTIVITIES:
            break
    return out


MIN_BODY_CHARS = 40     # 본문이 이보다 짧으면(이미지·첨부 공지) 제목에 적힌 날짜만 믿는다


def has_date_evidence(text: str, d: date) -> bool:
    """제목·본문에 이 날짜가 실제로 적혀 있는가: '7월 1일', '7/1', '07.01', '2026.07.01', '7월 ... ~ 1일', 표 형식의 '1일'(월이 따로 적힌 경우)."""
    m, dd = d.month, d.day
    pats = [rf'(?<!\d)0?{m}\s*월\s*0?{dd}\s*(?:일|\()', rf'(?<!\d)0?{m}\s*[./]\s*0?{dd}(?!\d)', rf'{d.year}\s*[.\-년]\s*0?{m}\s*[.\-월]\s*0?{dd}(?!\d)']
    if any(re.search(x, text) for x in pats):
        return True
    # 범위의 끝 날짜만 적은 표기('2026. 8. 26(수) ~ 31(월)', '7월 1일 ~ 31일', 표의 '23일(월)')
    return bool(re.search(rf'(?<!\d)0?{m}\s*(?:월|\||\.)', text) and re.search(rf'(?:~|–|-|부터|\|)\s*0?{dd}\s*(?:일|\()', text))


def _is_boundary(d: date) -> bool:
    return d.day == 1 or d.day == calendar.monthrange(d.year, d.month)[1]


def drop_unsupported(activities: list[ActivityIn], title: str, content: str) -> list[ActivityIn]:
    """공지에 적혀 있지 않은 날짜로 만든 활동은 버린다. AI가 '7월 중 예정'을 7/1~7/31로, '2학기 동안'을 9/1~12/31로 바꾸거나
    본문이 없는데 날짜를 짐작하는 경우를 막는다. 월의 1일·말일(대충 채운 흔적)이거나, 본문이 거의 없을 때의 날짜는 제목·본문에서 근거를 확인한다."""
    text = f'{title}\n{content}'
    short = len((content or '').strip()) < MIN_BODY_CHARS
    kept = []
    for a in activities:
        dates = [d for d in (a.start_date, a.end_date) if d]
        if any((short or _is_boundary(d)) and not has_date_evidence(text, d) for d in dates):
            continue
        kept.append(a)
    return kept


def to_analysis(result: AiResult, item: AnalysisInput, model: str) -> Analysis:
    t = result.target
    target = Target(affiliations=[a.value for a in t.affiliations], statuses=[s.value for s in t.statuses],
                    grades=sorted({g for g in t.grades if 1 <= g <= MAX_GRADE}),
                    majors=[m[:50] for m in t.majors][:10], dorm_only=t.dorm_only, international_only=t.international_only,
                    shuttle_only=t.shuttle_only)
    summary = re.sub(r'\s+', ' ', result.summary).strip()[:200] or item.title
    activities = drop_unsupported(to_activities(result.activities, item.posted_date), item.title, item.content)
    return Analysis(category=result.category, importance=result.importance, summary=summary, target=target,
                    buildings=_names(result.buildings)[:MAX_BUILDINGS], activities=activities, model=model)
