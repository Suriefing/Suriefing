from pydantic import BaseModel


class BuildingOut(BaseModel):
    id: int
    name: str
    category: str
    latitude: float | None
    longitude: float | None
    description: str | None
    notice_count: int                # 최근(한 달) 관련 공지 수
    followed: bool | None = None     # 로그인 시
