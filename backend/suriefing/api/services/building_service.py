"""캠퍼스맵: 건물 목록 + 최근 관련 공지 수 + 내 팔로우 여부."""
import re
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from suriefing.api.schemas.building import AlertOut, BuildingOut
from suriefing.api.schemas.post import BuildingRef
from suriefing.api.services.building_linker import resolve_buildings
from suriefing.shared.manual_data import CAMPUS_ALERT_KINDS, MANUAL_ALERTS
from suriefing.shared.models import Building, Post, PostActivity, PostActivitySession, PostBuilding, User, UserBuilding
from suriefing.shared.time_utils import today_kst, utcnow

RECENT_DAYS = 30
# 같은 소식인지 볼 때 제목을 비교하지 않는 종류. 같은 건물·날짜·시각의 정전·단수·개방은 제목이 달라도(예: '24시간 개방' / '24시간 운영') 같은 소식이다.
# 행사는 같은 날 같은 건물에서 서로 다른 행사가 열릴 수 있어 제목까지 비교한다.
TITLE_IGNORED_KINDS = {'power', 'water', 'network', 'construction', 'open'}
ALERT_AHEAD_DAYS = 30   # 소식은 지금 진행 중인 것과 앞으로 이 기간 안에 시작하는 것만 보여준다


def _title_key(text: str) -> str:
    """소식 제목을 비교용으로: 공백·기호·대소문자 차이를 무시한다."""
    return re.sub(r'[\W_]+', '', text).casefold()


def _alert(act: PostActivity, kind: str, start, end, start_time, end_time, location, today) -> AlertOut:
    return AlertOut(kind=kind, post_id=act.post_id, title=act.post.title, activity_title=act.title, start_date=start, end_date=end,
                    start_time=start_time, end_time=end_time, location=location, active=start <= today)


def collect_alerts(db: Session) -> tuple[dict[int, list[AlertOut]], list[AlertOut]]:
    """(건물 id → 소식들, 캠퍼스 전체 소식들). 건물은 활동마다 정한다(공지에 연결된 건물 전체가 아니다).
    - 세부 일정(sessions)이 있으면 줄마다 적힌 건물에 붙인다.
    - 없으면 AI 가 활동마다 뽑은 건물(activity_buildings), 없으면 활동의 장소(location)에서 건물을 찾아 붙인다. 그래도 못 찾으면 공지의 관련 건물이 하나뿐일 때만 그 건물에 붙이고(둘 이상이면 붙이지 않는다), 건물이 하나도 없으면 캠퍼스 전체 소식이다.
    소식(alert_kind)이 붙은 활동만 맵에 올린다. 근로학생 모집 같은 일반 활동은 장소가 건물이어도 올리지 않는다.
    같은 소식이 재공지로 여러 공지에 있으면(종류·날짜·시각·대상 범위가 같고, 행사는 제목도 같음) 가장 최근에 게시된 공지의 것만 남긴다."""
    today = today_kst()
    limit = today + timedelta(days=ALERT_AHEAD_DAYS)
    acts = db.scalars(select(PostActivity).where(PostActivity.alert_kind.is_not(None)).options(
        selectinload(PostActivity.post).selectinload(Post.buildings), selectinload(PostActivity.sessions).selectinload(PostActivitySession.buildings), selectinload(PostActivity.buildings)))
    all_buildings = list(db.scalars(select(Building)))
    names = {b.id: b.name for b in all_buildings}
    by_building: dict[int, list[AlertOut]] = {}
    campus: list[AlertOut] = []
    # 같은 소식(종류·제목·날짜·시각·대상 범위가 같음)이 재공지 등으로 여러 공지에 있으면 가장 최근에 게시된 공지의 것만 남긴다
    unique: dict[tuple, tuple[tuple, AlertOut, list[int], bool]] = {}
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
            scope = None if (wide or not building_ids) else tuple(sorted(set(building_ids)))     # None = 본교 전체
            key = (kind, None if kind in TITLE_IGNORED_KINDS else _title_key(act.title), start, end, st, et, scope)
            newest = (act.post.posted_at, act.post_id)
            if key in unique and unique[key][0] >= newest:
                continue
            unique[key] = (newest, _alert(act, kind, start, end, st, et, loc, today), building_ids, wide)
    for _, alert, building_ids, wide in unique.values():
        if building_ids and not wide:
            alert.buildings = [BuildingRef(id=bid, name=names[bid]) for bid in building_ids if bid in names]
            for bid in building_ids:
                by_building.setdefault(bid, []).append(alert)
        else:
            alert.campus_wide = True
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
            alert.campus_wide = True
            campus.append(alert)
            continue
        all_buildings = all_buildings if all_buildings is not None else list(db.scalars(select(Building)))
        matched = resolve_buildings(all_buildings, list(m.buildings))
        alert.buildings = [BuildingRef(id=b.id, name=b.name) for b in matched]
        for b in matched:
            by_building.setdefault(b.id, []).append(alert)


def campus_alerts(db: Session) -> list[AlertOut]:
    """캠퍼스 소식: 본교 전체 소식 + 모든 건물의 소식을 합친 것(오늘 진행 중이거나 앞으로 시작하는 것) 중 CAMPUS_ALERT_KINDS 에 있는 종류만. 같은 소식이 여러 건물에 붙어 있어도 한 번만 나오고,
    어느 건물 소식인지는 buildings, 본교 전체 대상이면 campus_wide 로 알 수 있다."""
    by_building, campus = collect_alerts(db)
    unique = {id(a): a for a in campus}
    for items in by_building.values():
        unique.update({id(a): a for a in items})      # 같은 소식 객체는 여러 건물 목록에 들어 있으므로 id 로 한 번만
    shown = [a for a in unique.values() if a.kind in CAMPUS_ALERT_KINDS]      # 보여 줄 종류만(shared/manual_data.py 의 CAMPUS_ALERT_KINDS)
    return sorted(shown, key=lambda a: (a.start_date, a.kind, a.activity_title))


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
