"""건물 시드: 프론트 캠퍼스맵(frontend/src/lib/campus.ts)과 이름·좌표가 맞아야 한다."""
import re
from pathlib import Path

from sqlalchemy import select

from suriefing.shared.database import SessionLocal
from suriefing.shared.models import Building, Channel
from suriefing.shared.seed.__main__ import run as seed
from suriefing.shared.seed.buildings import BUILDINGS, RENAMES

CAMPUS_TS = Path(__file__).resolve().parents[2] / 'frontend' / 'src' / 'lib' / 'campus.ts'
# 프론트에서 기숙사 A·B·C동은 백엔드의 '기숙사' 한 곳으로 연결한다
DORM_IDS = {'dorm-a', 'dorm-b', 'dorm-c'}


def _frontend_buildings() -> dict[str, tuple[float, float]]:
    src = CAMPUS_TS.read_text(encoding='utf-8')
    out = {}
    for m in re.finditer(r"\{([^{}]*?id:\s*'[^']+'[^{}]*?)\}", src, re.S):
        body = m.group(1)
        if re.search(r"id:\s*'(dorm-[abc])'", body):
            continue
        name = re.search(r"name:\s*'([^']*)'", body).group(1)
        out[name] = (float(re.search(r'lat:\s*([\d.]+)', body).group(1)), float(re.search(r'lng:\s*([\d.]+)', body).group(1)))
    return out


def test_seed_matches_frontend_campus():
    if not CAMPUS_TS.exists():
        return  # 백엔드만 따로 받은 경우
    seeded = {name: (lat, lng) for name, _c, _a, lat, lng in BUILDINGS if lat is not None}
    front = _frontend_buildings()
    assert set(front) <= set(seeded), f'프론트에만 있는 건물: {set(front) - set(seeded)}'
    for name, (lat, lng) in front.items():
        assert seeded[name] == (lat, lng), f'{name} 좌표가 프론트와 다름'
    assert seeded['기숙사'][0] and 126.9 < seeded['기숙사'][1] < 127.0   # 실제 캠퍼스 근처


def test_seed_is_unique_and_idempotent(client):
    names = [b[0] for b in BUILDINGS]
    assert len(names) == len(set(names))
    seed()
    seed()
    with SessionLocal() as db:
        assert len(db.scalars(select(Building)).all()) == len(BUILDINGS)
        # 채널의 기본 건물은 모두 시드에 있어야 한다
        for ch in db.scalars(select(Channel)):
            assert ch.default_building is None or ch.default_building in names


def test_seed_renames_old_buildings_without_duplicating(client):
    old, new = next(iter(RENAMES.items()))
    with SessionLocal() as db:
        b = db.scalar(select(Building).where(Building.name == new))
        b.name = old      # 이전 시드로 만들어진 DB 흉내
        db.commit()
    seed()
    with SessionLocal() as db:
        assert db.scalar(select(Building).where(Building.name == old)) is None
        assert db.scalar(select(Building).where(Building.name == new)) is not None
        assert len(db.scalars(select(Building)).all()) == len(BUILDINGS)
