"""공지 ↔ 건물 연결: 채널 기본 건물 + 제목/요약/본문에 건물 이름·별칭이 나오면 연결."""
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
