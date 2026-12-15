"""공지 ↔ 건물 연결(캠퍼스맵의 건물별 '관련 공지').

연결하는 건물: ① 제목에 이름·별칭이 나온 건물 ② 활동의 장소(location)와 세부 일정(sessions)의 건물 ③ 채널 기본 건물.
본문은 보지 않는다 — 본문에는 단과대학 이름이 소속·대상으로 나열되는 경우(전공배정, 교원 명단, 통계)가 많은데,
단과대학 이름이 건물 이름과 같아서 그 건물에 공지가 잘못 붙는다.
"""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from suriefing.shared.models import Building, Post


def _by_name(buildings: list[Building], text: str) -> list[Building]:
    """text 에 건물 이름·별칭(2자 이상)이 그대로 나오는 건물들."""
    return [b for b in buildings if any(len(n) >= 2 and n in text for n in (b.name, *(b.aliases or [])))]


def linked_buildings(db: Session, post: Post) -> list[Building]:
    buildings = list(db.scalars(select(Building)))
    found: dict[int, Building] = {b.id: b for b in _by_name(buildings, post.title)}
    for act in post.activities:
        if act.location:
            found.update({b.id: b for b in resolve_buildings(buildings, [act.location])})
        for session in act.sessions:
            found.update({b.id: b for b in session.buildings})
    default_name = post.channel.default_building
    if default_name:
        default = next((b for b in buildings if b.name == default_name), None)
        if default:
            found[default.id] = default
    return list(found.values())


def link_buildings(db: Session, post: Post) -> None:
    post.buildings = linked_buildings(db, post)


def relink_all(db: Session, apply: bool = False) -> list[dict]:
    """저장된 모든 공지의 건물 연결을 지금 기준(제목·활동 장소·세부 일정·채널 기본 건물)으로 다시 계산한다(AI 재분석 없음).
    바뀌는 공지만 돌려준다. apply=False 면 DB 는 건드리지 않는다."""
    from suriefing.shared.models import PostActivity
    out = []
    posts = db.scalars(select(Post).options(selectinload(Post.buildings), selectinload(Post.channel),
                                            selectinload(Post.activities).selectinload(PostActivity.sessions)))
    for post in posts:
        new = linked_buildings(db, post)
        before, after = {b.name for b in post.buildings}, {b.name for b in new}
        if before == after:
            continue
        out.append(dict(id=post.id, title=post.title[:50], removed=sorted(before - after), added=sorted(after - before)))
        if apply:
            post.buildings = new
    if apply:
        db.commit()
    return out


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
