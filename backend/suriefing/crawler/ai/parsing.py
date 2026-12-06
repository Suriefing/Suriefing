"""Claude 구조화 응답(AiResult) → Analysis. 형식(JSON·열거형)은 structured output 이 보장하므로 여기서는 값의 범위만 검증한다."""
import re
from datetime import date, timedelta

from pydantic import BaseModel

from suriefing.crawler.ai.base import AnalysisInput
from suriefing.shared.enums import Affiliation, Category, Importance
from suriefing.shared.schemas.ingest import Analysis, Target


class AiTarget(BaseModel):
    """Claude 에게 요구하는 출력 스키마(structured output). 기본값 없이 모든 항목을 채우게 한다."""
    affiliations: list[Affiliation]
    grades: list[int]
    majors: list[str]
    dorm_only: bool
    international_only: bool


class AiResult(BaseModel):
    category: Category
    importance: Importance
    summary: str
    deadline: date | None
    target: AiTarget


def _deadline(value: date | None, posted: date) -> date | None:
    """게시일 -1일 ~ +1년 범위를 벗어난 날짜는 모델의 연도 착각으로 보고 버린다."""
    if value is None:
        return None
    return value if posted - timedelta(days=1) <= value <= posted + timedelta(days=366) else None


def to_analysis(result: AiResult, item: AnalysisInput, model: str) -> Analysis:
    t = result.target
    target = Target(affiliations=[a.value for a in t.affiliations], grades=[g for g in t.grades if 1 <= g <= 6],
                    majors=[m[:50] for m in t.majors][:10], dorm_only=t.dorm_only, international_only=t.international_only)
    summary = re.sub(r'\s+', ' ', result.summary).strip()[:200] or item.title
    return Analysis(category=result.category, importance=result.importance, summary=summary,
                    deadline=_deadline(result.deadline, item.posted_date), target=target, model=model)
