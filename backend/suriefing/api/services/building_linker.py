"""공지 ↔ 건물 연결: 채널 기본 건물 + 제목/요약/본문에 건물 이름·별칭이 나오면 연결."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.shared.models import Building, Post


def link_buildings(db: Session, post: Post) -> None:
    text = f'{post.title}\n{post.summary or ""}\n{post.content[:3000]}'
    found: dict[int, Building] = {}
    for b in db.scalars(select(Building)):
        names = [b.name, *(b.aliases or [])]
        if any(len(n) >= 2 and n in text for n in names):
            found[b.id] = b
    default_name = post.channel.default_building
    if default_name:
        default = db.scalar(select(Building).where(Building.name == default_name))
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
