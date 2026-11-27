"""웹 푸시 전송(pywebpush). VAPID 키가 없으면 전송하지 않고 로그만 남긴다."""
import json

from pywebpush import WebPushException, webpush
from sqlalchemy.orm import Session

from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.models import PushSubscription

logger = getLogger(__name__)


def push_enabled() -> bool:
    return bool(settings.vapid_private_key and settings.vapid_public_key)


def send_to_subscription(db: Session, sub: PushSubscription, *, title: str, body: str, url: str, tag: str) -> bool:
    """성공 여부. 만료된 구독(404/410)은 삭제한다. 프론트 service worker는 payload(title/body/url/tag)를 표시하면 된다."""
    if not push_enabled():
        logger.warning('VAPID 키가 없어 푸시를 보내지 않음: %s', title)
        return False
    try:
        webpush(
            subscription_info={'endpoint': sub.endpoint, 'keys': {'p256dh': sub.p256dh, 'auth': sub.auth}},
            data=json.dumps({'title': title, 'body': body, 'url': url, 'tag': tag}, ensure_ascii=False),
            vapid_private_key=settings.vapid_private_key,
            vapid_claims={'sub': settings.vapid_subject},
            ttl=60 * 60 * 24,
        )
        return True
    except WebPushException as e:
        status = getattr(e.response, 'status_code', None)
        if status in (404, 410):
            db.delete(sub)
            db.commit()
            logger.info('만료된 푸시 구독 삭제 (user=%s)', sub.user_id)
        else:
            logger.error('푸시 전송 실패 (user=%s, status=%s): %s', sub.user_id, status, e)
        return False
