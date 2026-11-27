from fastapi import APIRouter, Depends, Header, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.deps import get_current_user
from suriefing.api.schemas.push import PushSubscriptionIn, VapidKeyOut
from suriefing.shared.config import settings
from suriefing.shared.database import get_db
from suriefing.shared.models import PushSubscription, User

router = APIRouter(prefix='/push', tags=['push'])


@router.get('/vapid-key', response_model=VapidKeyOut, summary='프론트가 pushManager.subscribe에 쓸 공개키')
def vapid_key():
    return VapidKeyOut(public_key=settings.vapid_public_key)


@router.post('/subscriptions', status_code=status.HTTP_204_NO_CONTENT, summary='이 기기의 푸시 구독 등록(같은 endpoint면 갱신)')
def subscribe(body: PushSubscriptionIn, user_agent: str = Header(default=''), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint)) or PushSubscription(endpoint=body.endpoint)
    sub.user_id, sub.p256dh, sub.auth, sub.user_agent = user.id, body.keys.p256dh, body.keys.auth, user_agent[:300]
    db.add(sub)
    db.commit()


@router.delete('/subscriptions', status_code=status.HTTP_204_NO_CONTENT, summary='이 기기의 푸시 구독 해제')
def unsubscribe(endpoint: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == endpoint, PushSubscription.user_id == user.id))
    if sub:
        db.delete(sub)
        db.commit()
