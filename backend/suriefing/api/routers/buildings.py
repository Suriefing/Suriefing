from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.deps import get_current_user, get_optional_user
from suriefing.api.schemas.building import BuildingOut
from suriefing.api.services import building_service
from suriefing.shared.database import get_db
from suriefing.shared.models import Building, User, UserBuilding

router = APIRouter(prefix='/buildings', tags=['buildings'])


@router.get('', response_model=list[BuildingOut], summary='캠퍼스맵 건물 목록(공지 수·팔로우 여부 포함)')
def list_buildings(q: str | None = Query(None, description='건물 이름 검색'), following: bool = Query(False, description='팔로잉만'),
                   user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    return building_service.list_buildings(db, user, q, following)


@router.put('/{building_id}/follow', status_code=status.HTTP_204_NO_CONTENT, summary='건물 팔로우(관련 공지 우선 알림)')
def follow(building_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if db.get(Building, building_id) is None:
        raise HTTPException(404, '건물을 찾을 수 없습니다.')
    if db.get(UserBuilding, (user.id, building_id)) is None:
        db.add(UserBuilding(user_id=user.id, building_id=building_id))
        db.commit()


@router.delete('/{building_id}/follow', status_code=status.HTTP_204_NO_CONTENT, summary='건물 팔로우 해제')
def unfollow(building_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(UserBuilding, (user.id, building_id))
    if row:
        db.delete(row)
        db.commit()
