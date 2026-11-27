"""LLM 응답(JSON 문자열) → Analysis. 모델이 형식을 조금 어겨도 최대한 복구하고, 값은 항상 검증한다."""
import json
import re
from datetime import date, timedelta

from suriefing.crawler.ai.base import AnalysisInput
from suriefing.shared.enums import Category, Importance
from suriefing.shared.schemas.ingest import Analysis, Target


def extract_json(text: str) -> dict:
    """코드블록/앞뒤 설명이 섞여 있어도 첫 JSON 객체를 꺼낸다."""
    text = re.sub(r'```(?:json)?', '', text)
    start, end = text.find('{'), text.rfind('}')
    if start < 0 or end <= start:
        raise ValueError(f'JSON 객체가 없음: {text[:100]!r}')
    return json.loads(text[start:end + 1])


def _enum(value, enum_cls, default):
    try:
        return enum_cls(value)
    except ValueError:
        return default


def _deadline(value, posted: date) -> date | None:
    """게시일 -1일 ~ +1년 범위를 벗어난 날짜는 모델의 연도 착각으로 보고 버린다."""
    if not value:
        return None
    try:
        d = date.fromisoformat(str(value)[:10])
    except ValueError:
        return None
    return d if posted - timedelta(days=1) <= d <= posted + timedelta(days=366) else None


def to_analysis(raw: dict, item: AnalysisInput, model: str) -> Analysis:
    t = raw.get('target') or {}
    target = Target(
        affiliations=[a for a in (t.get('affiliations') or []) if a in ('undergrad', 'grad', 'staff')],
        grades=[int(g) for g in (t.get('grades') or []) if str(g).isdigit() and 1 <= int(g) <= 6],
        majors=[str(m)[:50] for m in (t.get('majors') or [])][:10],
        dorm_only=bool(t.get('dorm_only')), international_only=bool(t.get('international_only')),
    )
    summary = re.sub(r'\s+', ' ', str(raw.get('summary') or '')).strip()[:200] or item.title
    return Analysis(category=_enum(raw.get('category'), Category, Category.ETC),
                    importance=_enum(raw.get('importance'), Importance, Importance.NORMAL),
                    summary=summary, deadline=_deadline(raw.get('deadline'), item.posted_date), target=target, model=model)
