from datetime import date

from pydantic import BaseModel, Field


class EventOut(BaseModel):
    id: int
    kind: str                        # mine(내가 담은 일정) | academic(학사일정)
    title: str
    start_date: date
    end_date: date | None
    d_day: int | None
    post_id: int | None = None
    memo: str | None = None


class MonthOut(BaseModel):
    year: int
    month: int
    events: list[EventOut]           # 해당 월과 겹치는 모든 일정


class EventCreateIn(BaseModel):
    post_id: int | None = None       # 공지에서 담기: 제목/마감일 자동 채움
    title: str | None = Field(default=None, max_length=300)
    start_date: date | None = None
    end_date: date | None = None
    memo: str | None = Field(default=None, max_length=500)
