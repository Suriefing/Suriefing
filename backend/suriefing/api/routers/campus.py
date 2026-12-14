from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from suriefing.api.schemas.building import AlertOut
from suriefing.api.services import building_service
from suriefing.shared.database import get_db

router = APIRouter(prefix='/campus', tags=['campus'])


@router.get('/alerts', response_model=list[AlertOut], summary='캠퍼스 전체 소식(본교 전체 정전·단수, 축제 등) — 진행 중이거나 곧 시작하는 것')
def campus_alerts(db: Session = Depends(get_db)):
    return building_service.campus_alerts(db)
