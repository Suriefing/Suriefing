from datetime import date, datetime

from pydantic import BaseModel

from suriefing.shared.schemas.ingest import Target


class ChannelOut(BaseModel):
    key: str
    name: str


class BuildingRef(BaseModel):
    id: int
    name: str


class ActivityOut(BaseModel):
    """공지 안의 활동 하나. '일정에 추가하기'는 활동 단위로 POST /me/events {activity_id}."""
    id: int
    title: str                       # 캘린더용 짧은 일정명
    apply_start: date | None
    apply_end: date | None           # 신청 마감
    start_date: date | None          # 활동 시작일
    end_date: date | None
    start_time: str | None           # 'HH:MM'
    end_time: str | None
    location: str | None
    saved: bool | None = None        # 로그인 시: 이 활동을 내 일정에 담았는지
    saved_event_id: int | None = None


class PostOut(BaseModel):
    id: int
    channel: ChannelOut
    title: str
    summary: str | None
    category: str | None
    importance: str                  # urgent|required|recommended|normal
    posted_at: datetime              # UTC
    deadline: date | None
    d_day: int | None                # 마감까지 남은 일수(오늘=0)
    url: str
    is_new: bool
    is_pinned: bool
    has_attachment: bool
    buildings: list[BuildingRef]
    matches_me: bool | None = None   # 로그인 시: 내 프로필에 해당하는 공지인지
    saved: bool | None = None        # 로그인 시: 내 일정에 담았는지
    saved_event_id: int | None = None  # 담았다면 그 일정 id (취소할 때 DELETE /me/events/{id} 에 쓴다)
    is_read: bool | None = None      # 로그인 시: 상세를 열어 본 공지인지 (PUT /posts/{id}/read 로 기록)


class PostDetailOut(PostOut):
    content: str
    author: str | None
    target: Target
    activities: list[ActivityOut]    # 활동별 일정(없으면 빈 목록 → 공지 단위 마감일로 담기)


class PostListOut(BaseModel):
    items: list[PostOut]
    total: int
    page: int
    size: int
