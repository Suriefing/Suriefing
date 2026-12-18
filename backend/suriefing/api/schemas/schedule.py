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
    start_time: str | None = None    # 'HH:MM' 시작일의 시각
    end_time: str | None = None      # 종료일의 시각
    location: str | None = None
    alert_kind: str | None = None    # 시설·행사 소식이면 power|water|network|construction|event|open
    campus_wide: bool = False        # 세부 일정이 본교 전체 대상
    session_label: str | None = None # 세부 일정 줄의 제목('1차', '솔로 콘서트'). title 은 일정(활동) 제목 그대로이고 이 값은 줄마다 따로 붙는다. 없으면 null
    buildings: list[BuildingRef] = Field(default_factory=list)   # 세부 일정이 적용되는 건물(건물별 단수 등)
    session_ids: list[int] | None = None   # 담은 활동 일정이 담고 있는 세부 일정 id 들(이 일정의 모든 줄). 세부 일정이 없거나 직접 추가한 일정이면 null


class MonthOut(BaseModel):
    year: int
    month: int
    events: list[EventOut]           # 해당 월과 겹치는 모든 일정


class EventCreateIn(BaseModel):
    activity_id: int | None = None   # 공지 안의 활동 담기: 일정명·날짜·시간·장소·세부 일정을 활동에서 자동 복사
    session_ids: list[int] | None = Field(default=None, max_length=50)   # 활동의 세부 일정 중 담을 것(활동의 sessions[].id). 없으면 전체. 활동에 세부 일정이 있을 때만. 이미 담은 활동이면 담은 세부 일정을 이 선택으로 바꾼다(기간도 다시 계산)
    post_id: int | None = None       # 활동이 없는 공지에서 담기: 제목/마감일 자동 채움
    title: str | None = Field(default=None, max_length=300)
    start_date: date | None = None
    end_date: date | None = None
    memo: str | None = Field(default=None, max_length=500)

