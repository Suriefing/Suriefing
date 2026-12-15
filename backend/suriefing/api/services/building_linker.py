"""공지 ↔ 건물 연결(캠퍼스맵의 건물별 '관련 공지').

AI 분석이 공지와 관련된 건물을 뽑아 오면(names) 그 건물 + 세부 일정의 건물 + 채널 기본 건물을 연결한다.
AI 가 아닌 분석(규칙 기반)이라 names 가 없으면(None) 제목·요약·본문(앞 3000자)에 건물 이름·별칭이 나오는지로 찾는다.
"""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.shared.models import Building, Post


def link_buildings(db: Session, post: Post, names: list[str] | None = None) -> None:
    buildings = list(db.scalars(select(Building)))
    found: dict[int, Building] = {}
    if names is None:
        text = f'{post.title}\n{post.summary or ""}\n{post.content[:3000]}'
        found.update({b.id: b for b in buildings if any(len(n) >= 2 and n in text for n in (b.name, *(b.aliases or [])))})
    else:
        found.update({b.id: b for b in resolve_buildings(buildings, names)})
        for act in post.activities:
            for session in act.sessions:
                found.update({b.id: b for b in session.buildings})
    default_name = post.channel.default_building
    if default_name:
        default = next((b for b in buildings if b.name == default_name), None)
        if default:
            found[default.id] = default
    post.buildings = list(found.values())


def _norm(text: str) -> str:
    return re.sub(r'\s+', '', text).lower()


def resolve_buildings(buildings: list[Building], names: list[str]) -> list[Building]:
    """공지에 적힌 건물 이름들을 건물 목록과 연결한다. 띄어쓰기를 무시하고(예: '2 공학관'='2공학관'),
    이름·별칭과 같거나 이름·별칭이 들어 있으면 같은 건물로 본다. 목록에 없는 건물은 건너뛴다."""
    found: dict[int, Building] = {}
    for raw in names:
        n = _norm(raw)
        if not n:
            continue
        exact = [b for b in buildings if n in {_norm(x) for x in (b.name, *(b.aliases or []))}]
        hit = exact or [b for b in buildings if any(len(_norm(x)) >= 2 and _norm(x) in n for x in (b.name, *(b.aliases or [])))]
        for b in hit[:1]:
            found[b.id] = b
    return list(found.values())
