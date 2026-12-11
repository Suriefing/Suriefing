"""Claude 구조화 응답(AiResult) → Analysis. 형식(JSON·열거형)은 structured output 이 보장하므로 여기서는 값의 범위만 검증한다."""
import re
from datetime import date, timedelta

from pydantic import BaseModel

from suriefing.crawler.ai.base import AnalysisInput
from suriefing.shared.enums import Affiliation, Category, Importance
from suriefing.shared.schemas.ingest import ActivityIn, Analysis, Target


class AiTarget(BaseModel):
    """Claude 에게 요구하는 출력 스키마(structured output). 기본값 없이 모든 항목을 채우게 한다."""
    affiliations: list[Affiliation]
    grades: list[int]
    majors: list[str]
    dorm_only: bool
    international_only: bool
    shuttle_only: bool


class AiActivity(BaseModel):
    """공지 안의 활동 하나(프로그램·행사·신청 건). 공지에 적힌 값만 채우고 없으면 null."""
    title: str
    apply_start: date | None
    apply_end: date | None
    start_date: date | None
    end_date: date | None
    start_time: str | None
    end_time: str | None
    location: str | None


class AiResult(BaseModel):
    category: Category
    importance: Importance
    summary: str
    deadline: date | None
    target: AiTarget
    activities: list[AiActivity]


MAX_ACTIVITIES = 10
_TIME = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')


def _deadline(value: date | None, posted: date) -> date | None:
    """게시일 -1일 ~ +1년 범위를 벗어난 날짜는 모델의 연도 착각으로 보고 버린다."""
    if value is None:
        return None
    return value if posted - timedelta(days=1) <= value <= posted + timedelta(days=366) else None


def _in_range(value: date | None, posted: date) -> date | None:
    """게시일 -30일 ~ +1년 범위 밖이면 연도 착각으로 보고 버린다(활동일은 게시일 이전일 수도 있어 마감보다 느슨하게)."""
    if value is None:
        return None
    return value if posted - timedelta(days=30) <= value <= posted + timedelta(days=366) else None


def _time(value: str | None) -> str | None:
    value = (value or '').strip()
    return value if _TIME.match(value) else None


def _clean_end(start: date | None, end: date | None) -> date | None:
    return end if start and end and end > start else None   # 시작이 없거나 같은 날/앞서는 종료일은 의미 없음


def to_activities(items: list[AiActivity], posted: date) -> list[ActivityIn]:
    """날짜가 하나도 없는 활동(일정으로 담을 수 없음)은 버리고, 값의 범위를 정리한다."""
    out: list[ActivityIn] = []
    for a in items:
        apply_start, apply_end = _in_range(a.apply_start, posted), _in_range(a.apply_end, posted)
        start, end = _in_range(a.start_date, posted), _in_range(a.end_date, posted)
        if apply_start and apply_end and apply_end < apply_start:
            apply_start = None
        title = re.sub(r'\s+', ' ', a.title).strip()[:100]
        if not title or not (apply_end or apply_start or start):
            continue
        start_time = _time(a.start_time) if start else None
        out.append(ActivityIn(
            title=title, apply_start=apply_start, apply_end=apply_end,
            start_date=start, end_date=_clean_end(start, end), start_time=start_time,
            end_time=_time(a.end_time) if start_time else None, location=(re.sub(r'\s+', ' ', a.location or '').strip()[:100] or None)))
        if len(out) >= MAX_ACTIVITIES:
            break
    return out


def to_analysis(result: AiResult, item: AnalysisInput, model: str) -> Analysis:
    t = result.target
    target = Target(affiliations=[a.value for a in t.affiliations], grades=[g for g in t.grades if 1 <= g <= 6],
                    majors=[m[:50] for m in t.majors][:10], dorm_only=t.dorm_only, international_only=t.international_only,
                    shuttle_only=t.shuttle_only)
    summary = re.sub(r'\s+', ' ', result.summary).strip()[:200] or item.title
    activities = to_activities(result.activities, item.posted_date)
    deadline = _deadline(result.deadline, item.posted_date)
    if deadline is None:  # 공지 전체 마감이 비었으면 활동들의 신청 마감 중 가장 이른 것
        deadline = min((a.apply_end for a in activities if a.apply_end and a.apply_end >= item.posted_date), default=None)
    return Analysis(category=result.category, importance=result.importance, summary=summary, deadline=deadline, target=target,
                    activities=activities, model=model)
