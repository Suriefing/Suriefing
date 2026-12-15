"""캠퍼스맵: 건물 목록 + 최근 관련 공지 수 + 내 팔로우 여부."""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from suriefing.api.schemas.building import AlertOut, BuildingOut
from suriefing.api.services.building_linker import resolve_buildings
from suriefing.shared.manual_data import MANUAL_ALERTS
from suriefing.shared.models import Building, Post, PostActivity, PostActivitySession, PostBuilding, User, UserBuilding
from suriefing.shared.time_utils import today_kst, utcnow

RECENT_DAYS = 30
ALERT_AHEAD_DAYS = 30   # 소식은 지금 진행 중인 것과 앞으로 이 기간 안에 시작하는 것만 보여준다


def _alert(act: PostActivity, kind: str, start, end, start_time, end_time, location, today) -> AlertOut:
    return AlertOut(kind=kind, post_id=act.post_id, title=act.post.title, activity_title=act.title, start_date=start, end_date=end,
                    start_time=start_time, end_time=end_time, location=location, active=start <= today)


def collect_alerts(db: Session) -> tuple[dict[int, list[AlertOut]], list[AlertOut]]:
    """(건물 id → 소식들, 캠퍼스 전체 소식들). 건물은 활동마다 정한다(공지에 연결된 건물 전체가 아니다).
    - 세부 일정(sessions)이 있으면 줄마다 적힌 건물에 붙인다.
    - 없으면 AI 가 활동마다 뽑은 건물(activity_buildings), 없으면 활동의 장소(location)에서 건물을 찾아 붙인다. 그래도 못 찾으면 공지의 관련 건물이 하나뿐일 때만 그 건물에 붙이고(둘 이상이면 붙이지 않는다), 건물이 하나도 없으면 캠퍼스 전체 소식이다.
    소식(alert_kind)이 붙은 활동만 맵에 올린다. 근로학생 모집 같은 일반 활동은 장소가 건물이어도 올리지 않는다."""
    today = today_kst()
    limit = today + timedelta(days=ALERT_AHEAD_DAYS)
    acts = db.scalars(select(PostActivity).where(PostActivity.alert_kind.is_not(None)).options(
        selectinload(PostActivity.post).selectinload(Post.buildings), selectinload(PostActivity.sessions).selectinload(PostActivitySession.buildings), selectinload(PostActivity.buildings)))
    all_buildings = list(db.scalars(select(Building)))
    by_building: dict[int, list[AlertOut]] = {}
    campus: list[AlertOut] = []
    for act in acts:
        if act.sessions:
            rows = [(x.start_date, x.end_date, x.start_time, x.end_time, x.location, x.campus_wide, [b.id for b in x.buildings]) for x in act.sessions]
        elif act.start_date or act.end_date:
            located = [b.id for b in act.buildings]                  # AI 가 활동마다 뽑은 건물이 가장 정확하다
            if not located and act.location:                         # 예전 데이터: 장소에서 건물 이름을 찾는다
                located = [b.id for b in resolve_buildings(all_buildings, [act.location])]
            if not located:    # 마지막 대체: 공지의 관련 건물이 하나뿐이면 그 건물. 둘 이상이면 어느 건물인지 알 수 없어 붙이지 않는다
                post_buildings = [b.id for b in act.post.buildings]
                if len(post_buildings) > 1:
                    continue
                located = post_buildings        # 하나면 그 건물, 하나도 없으면 빈 목록(캠퍼스 전체 소식)
            if act.start_date:
                rows = [(act.start_date, act.end_date, act.start_time, act.end_time, act.location, False, located)]
            else:   # 마감일만 있으면 마감일·마감 시각을 시작으로 본다
                rows = [(act.end_date, None, act.end_time, None, act.location, False, located)]
        else:
            continue
        kind = act.alert_kind
        for start, end, st, et, loc, wide, building_ids in rows:
            if (end or start) < today or start > limit:
                continue
            alert = _alert(act, kind, start, end, st, et, loc, today)
            if building_ids and not wide:
                for bid in building_ids:
                    by_building.setdefault(bid, []).append(alert)
            else:
                campus.append(alert)
    _add_manual_alerts(db, today, by_building, campus)
    for items in (campus, *by_building.values()):
        items.sort(key=lambda a: (a.start_date, a.kind))
    return by_building, campus


def _add_manual_alerts(db: Session, today, by_building: dict[int, list[AlertOut]], campus: list[AlertOut]) -> None:
    """shared/manual_data.py 의 수동 소식. 종료일이 없으면 끝날 때까지(항목을 고칠 때까지) 계속 보여 준다."""
    limit = today + timedelta(days=ALERT_AHEAD_DAYS)
    all_buildings = None
    for m in MANUAL_ALERTS:
        if (m.end_date and m.end_date < today) or m.start_date > limit:
            continue
        post = db.get(Post, m.post_id) if m.post_id else None
        alert = AlertOut(kind=m.kind, post_id=m.post_id if post else None, title=post.title if post else m.title, activity_title=m.title,
                         start_date=m.start_date, end_date=m.end_date, start_time=None, end_time=None, location=m.location,
                         active=m.start_date <= today)
        if not m.buildings:
            campus.append(alert)
            continue
        all_buildings = all_buildings if all_buildings is not None else list(db.scalars(select(Building)))
        for b in resolve_buildings(all_buildings, list(m.buildings)):
            by_building.setdefault(b.id, []).append(alert)


def campus_alerts(db: Session) -> list[AlertOut]:
    return collect_alerts(db)[1]


def list_buildings(db: Session, user: User | None, q: str | None, following_only: bool) -> list[BuildingOut]:
    since = utcnow() - timedelta(days=RECENT_DAYS)
    counts = dict(db.execute(
        select(PostBuilding.building_id, func.count()).join(Post, Post.id == PostBuilding.post_id)
        .where(Post.posted_at >= since).group_by(PostBuilding.building_id)).all())
    alerts, _campus = collect_alerts(db)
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
                               followed=(b.id in followed) if followed is not None else None, alerts=alerts.get(b.id, [])))
    return out
