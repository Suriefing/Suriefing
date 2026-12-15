"""학식 조회."""
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from suriefing.api.schemas.cafeteria import CafeteriaDayOut, CafeteriaOut, CafeteriaWeekOut, MealOut
from suriefing.shared.manual_data import CAFETERIA_OVERRIDES
from suriefing.shared.models import Cafeteria, Meal
from suriefing.shared.time_utils import week_range

LABEL = {'breakfast': '조식', 'lunch': '중식', 'dinner': '석식'}
NO_MENU = '등록된 식단이 없습니다'
ORDER = {'breakfast': 0, 'lunch': 1, 'dinner': 2}


def day_menu(db: Session, day: date) -> CafeteriaOut:
    meals = db.scalars(select(Meal).where(Meal.date == day).options(selectinload(Meal.cafeteria))).all()
    by_cafe: dict[int, list[Meal]] = {}
    for m in meals:
        by_cafe.setdefault(m.cafeteria_id, []).append(m)
    out = []
    for cafe in db.scalars(select(Cafeteria).order_by(Cafeteria.sort_order, Cafeteria.id)):
        items = sorted(by_cafe.get(cafe.id, []), key=lambda m: (ORDER.get(m.meal_type, 9), m.corner))
        overrides = [o for o in CAFETERIA_OVERRIDES if o.cafeteria_key == cafe.key and o.start_date <= day <= o.end_date]
        closed = next((o for o in overrides if o.closed), None)
        if closed:   # 운영하지 않는 기간: 식단을 숨기고 안내만 보여 준다
            out.append(CafeteriaDayOut(key=cafe.key, name=cafe.name, location=cafe.location, meals=[], message=closed.note or NO_MENU))
            continue
        meals = []
        for m in items:
            o = next((o for o in overrides if o.meal_type in (None, m.meal_type)), None)
            start, end = (o.start_time or m.start_time, o.end_time or m.end_time) if o else (m.start_time, m.end_time)
            meals.append(MealOut(meal_type=m.meal_type, label=LABEL.get(m.meal_type, m.meal_type), corner=m.corner, menu=m.menu,
                                 start_time=start, end_time=end, price=m.price))
        notice = next((o.note for o in overrides if o.note), None)
        out.append(CafeteriaDayOut(key=cafe.key, name=cafe.name, location=cafe.location, meals=meals, notice=notice,
                                   message=None if meals else NO_MENU))
    return CafeteriaOut(date=day, cafeterias=out)


def week_menu(db: Session, base: date) -> CafeteriaWeekOut:
    start, end = week_range(base)
    return CafeteriaWeekOut(week_start=start, week_end=end, days=[day_menu(db, start + timedelta(days=i)) for i in range(7)])
