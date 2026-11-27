from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.deps import require_internal_key
from suriefing.shared.database import get_db
from suriefing.shared.logger import getLogger
from suriefing.shared.models import Cafeteria, Meal
from suriefing.shared.schemas.ingest import MealsIn

router = APIRouter(prefix='/internal/meals', tags=['internal'], dependencies=[Depends(require_internal_key)])
logger = getLogger(__name__)


@router.put('', summary='식단 입력(식당·날짜·식사·코너 기준 upsert)')
def put_meals(body: MealsIn, db: Session = Depends(get_db)):
    cafes: dict[str, Cafeteria] = {}
    created = updated = 0
    for m in body.meals:
        cafe = cafes.get(m.cafeteria_key) or db.scalar(select(Cafeteria).where(Cafeteria.key == m.cafeteria_key))
        if cafe is None:
            cafe = Cafeteria(key=m.cafeteria_key, name=m.cafeteria_name, location=m.location, sort_order=db.query(Cafeteria).count())
            db.add(cafe)
            db.flush()
        cafes[m.cafeteria_key] = cafe
        row = db.scalar(select(Meal).where(Meal.cafeteria_id == cafe.id, Meal.date == m.date, Meal.meal_type == m.meal_type.value, Meal.corner == m.corner))
        if row is None:
            row = Meal(cafeteria_id=cafe.id, date=m.date, meal_type=m.meal_type.value, corner=m.corner)
            db.add(row)
            created += 1
        else:
            updated += 1
        row.menu, row.start_time, row.end_time, row.price = m.menu, m.start_time, m.end_time, m.price
    db.commit()
    logger.info('식단 입력: 신규 %d건, 갱신 %d건', created, updated)
    return {'created': created, 'updated': updated}
