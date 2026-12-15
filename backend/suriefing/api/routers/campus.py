from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from suriefing.api.schemas.building import AlertOut
from suriefing.api.services import building_service
from suriefing.shared.database import get_db

router = APIRouter(prefix='/campus', tags=['campus'])


@router.get('/alerts', response_model=list[AlertOut], summary='캠퍼스 소식 — 본교 전체 소식과 모든 건물의 소식을 합쳐서, 오늘 진행 중이거나 앞으로 시작하는 것(어느 건물인지는 buildings, 본교 전체는 campus_wide)')
def campus_alerts(db: Session = Depends(get_db)):
    return building_service.campus_alerts(db)
