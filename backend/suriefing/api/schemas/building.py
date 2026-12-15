from datetime import date

from pydantic import BaseModel, Field


class AlertOut(BaseModel):
    """건물(또는 캠퍼스 전체)의 소식 하나: 정전·단수·인터넷·공사·행사. 공지 분석(AI)의 활동 세부 일정에서 만든다."""
    kind: str                        # power|water|network|construction|event|open
    post_id: int | None              # 수동 등록 소식(shared/manual_data.py)은 공지가 없을 수 있다
    title: str                       # 공지 제목
    activity_title: str              # 활동 이름 (예: '물탱크 청소 단수')
    start_date: date
    end_date: date | None
    start_time: str | None           # 'HH:MM' (시작일 시각)
    end_time: str | None             # 종료일 시각
    location: str | None             # 공지에 적힌 건물·장소 원문
    active: bool                     # 오늘이 기간 안이면 true, 아직 시작 전이면 false


class BuildingOut(BaseModel):
    id: int
    name: str
    category: str
    latitude: float | None
    longitude: float | None
    description: str | None
    notice_count: int                # 최근(한 달) 관련 공지 수
    followed: bool | None = None     # 로그인 시
    alerts: list[AlertOut] = Field(default_factory=list)   # 지금 진행 중이거나 곧 시작하는 소식(날짜순)
