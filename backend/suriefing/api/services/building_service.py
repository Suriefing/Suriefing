"""캠퍼스맵: 건물 목록 + 최근 관련 공지 수 + 내 팔로우 여부."""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from suriefing.api.schemas.building import BuildingOut
from suriefing.shared.models import Building, Post, PostBuilding, User, UserBuilding
from suriefing.shared.time_utils import utcnow

RECENT_DAYS = 30


def list_buildings(db: Session, user: User | None, q: str | None, following_only: bool) -> list[BuildingOut]:
    since = utcnow() - timedelta(days=RECENT_DAYS)
    counts = dict(db.execute(
        select(PostBuilding.building_id, func.count()).join(Post, Post.id == PostBuilding.post_id)
        .where(Post.posted_at >= since).group_by(PostBuilding.building_id)).all())
    followed = set(db.scalars(select(UserBuilding.building_id).where(UserBuilding.user_id == user.id))) if user else None

    stmt = select(Building).order_by(Building.id)
    if q:
        stmt = stmt.where(Building.name.like(f'%{q}%'))
    out = []
    for b in db.scalars(stmt):
        if following_only and (followed is None or b.id not in followed):
            continue
        out.append(BuildingOut(id=b.id, name=b.name, category=b.category, latitude=b.latitude, longitude=b.longitude,
                               description=b.description, notice_count=counts.get(b.id, 0),
                               followed=(b.id in followed) if followed is not None else None))
    return out
