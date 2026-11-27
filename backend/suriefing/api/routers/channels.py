from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.schemas.post import ChannelOut
from suriefing.shared.database import get_db
from suriefing.shared.models import Channel

router = APIRouter(prefix='/channels', tags=['channels'])


@router.get('', response_model=list[ChannelOut], summary='공지 채널 목록(홈 필터 칩 순서)')
def list_channels(db: Session = Depends(get_db)):
    return [ChannelOut(key=c.key, name=c.name) for c in db.scalars(select(Channel).where(Channel.is_active).order_by(Channel.sort_order))]
