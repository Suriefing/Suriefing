from datetime import date

from pydantic import BaseModel

from suriefing.api.schemas.cafeteria import CafeteriaDayOut
from suriefing.api.schemas.schedule import EventOut


class TopDeadlineOut(BaseModel):
    post_id: int
    title: str
    d_day: int


class HomeOut(BaseModel):
    date: date
    nickname: str | None             # 비로그인 시 null
    new_count: int                   # 새 공지 N건
    unread_count: int | None         # 읽지 않은 '맞춤' 공지 N건(최근 UNREAD_DAYS 안, 대상이 정해져 내 정보와 맞는 것(+건물/시설물 공지)만 — GET /posts?unread=true&for_me=true 의 total). 비로그인 시 null
    deadline_week_count: int         # 이번 주 마감 N건
    top_deadline: TopDeadlineOut | None
    upcoming_events: list[EventOut]  # '다가오는 일정'
    today_meals: list[CafeteriaDayOut]  # '오늘 학식'
