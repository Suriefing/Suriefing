"""초기 데이터 입력: uv run python -m suriefing.shared.seed  (여러 번 실행해도 안전)."""
from sqlalchemy import select

from suriefing.shared.database import SessionLocal
from suriefing.shared.logger import getLogger
from suriefing.shared.models import Building, Channel
from suriefing.shared.seed.buildings import BUILDINGS, RENAMES
from suriefing.shared.seed.channels import CHANNELS

logger = getLogger(__name__)


def run() -> None:
    with SessionLocal() as db:
        for order, (key, name, building) in enumerate(CHANNELS):
            ch = db.scalar(select(Channel).where(Channel.key == key)) or Channel(key=key)
            ch.name, ch.sort_order, ch.default_building = name, order, building
            db.add(ch)
        for old, new in RENAMES.items():  # 이미 시드된 DB: 건물이 중복되지 않게 이름만 바꾼다(공지 연결 유지)
            old_b = db.scalar(select(Building).where(Building.name == old))
            if old_b and not db.scalar(select(Building).where(Building.name == new)):
                old_b.name = new
                db.flush()
        for name, category, aliases, lat, lng in BUILDINGS:
            b = db.scalar(select(Building).where(Building.name == name)) or Building(name=name)
            b.category, b.aliases, b.latitude, b.longitude = category, aliases, lat, lng
            db.add(b)
        db.commit()
    logger.info('시드 완료: 채널 %d개, 건물 %d개', len(CHANNELS), len(BUILDINGS))


if __name__ == '__main__':
    run()
