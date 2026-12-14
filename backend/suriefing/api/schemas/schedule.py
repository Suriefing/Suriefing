from datetime import date

from pydantic import BaseModel, Field

from suriefing.api.schemas.post import BuildingRef


class EventOut(BaseModel):
    id: int
    kind: str                        # mine(내가 담은 일정) | academic(학사일정)
    title: str
    start_date: date
    end_date: date | None
    d_day: int | None
    post_id: int | None = None
    memo: str | None = None
    activity_id: int | None = None
    phase: str | None = None         # 활동 일정이면 apply(신청 기간) | activity(활동 기간). 같은 일정(id)이 두 줄로 나온다
    start_time: str | None = None    # 'HH:MM'. 신청 줄이면 신청 시작 시각, 활동 줄이면 활동(또는 세부 일정) 시작 시각
    end_time: str | None = None      # 신청 줄이면 신청 마감 시각, 활동 줄이면 종료 시각
    location: str | None = None
    alert_kind: str | None = None    # 시설·행사 소식이면 power|water|network|construction|event
    campus_wide: bool = False        # 세부 일정이 본교 전체 대상
    buildings: list[BuildingRef] = Field(default_factory=list)   # 세부 일정이 적용되는 건물(건물별 단수 등)


class MonthOut(BaseModel):
    year: int
    month: int
    events: list[EventOut]           # 해당 월과 겹치는 모든 일정


class EventCreateIn(BaseModel):
    activity_id: int | None = None   # 공지 안의 활동 담기: 일정명·신청기한·활동일시·장소를 활동에서 자동 복사
    post_id: int | None = None       # 활동이 없는 공지에서 담기: 제목/마감일 자동 채움
    title: str | None = Field(default=None, max_length=300)
    start_date: date | None = None
    end_date: date | None = None
    memo: str | None = Field(default=None, max_length=500)
