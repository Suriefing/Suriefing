from pydantic import BaseModel


class VapidKeyOut(BaseModel):
    public_key: str


class PushKeys(BaseModel):
    p256dh: str
    auth: str


class PushSubscriptionIn(BaseModel):
    """브라우저 PushSubscription.toJSON() 형태 그대로."""
    endpoint: str
    keys: PushKeys
