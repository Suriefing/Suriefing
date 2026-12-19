from datetime import date, datetime

from pydantic import BaseModel

from suriefing.shared.schemas.ingest import Target


class ChannelOut(BaseModel):
    key: str
    name: str


class BuildingRef(BaseModel):
    id: int
    name: str


class SessionOut(BaseModel):
    """활동의 세부 일정 한 줄 (건물별 단수, 일차별 정전 등)."""
    id: int                          # 일정 담기에서 일부만 고를 때 쓴다: POST /me/events {activity_id, session_ids}
    start_date: date
    end_date: date | None
    start_time: str | None
    end_time: str | None
    location: str | None             # 공지에 적힌 건물·장소 원문
    campus_wide: bool                # 본교 전체
    label: str | None = None         # 줄의 제목: 차수('1차', '2회차')나 줄마다 다른 이름('솔로 콘서트'). 건물·날짜만으로 구분되는 줄은 null
    buildings: list[BuildingRef]     # 건물 목록과 연결된 건물


class ActivityOut(BaseModel):
    """공지 안의 활동 하나. '일정에 추가하기'는 활동 단위로 POST /me/events {activity_id}."""
    id: int
    title: str                       # 캘린더용 짧은 일정명
    start_date: date | None          # 시작일 (세부 일정이 있으면 가장 이른 날). 활동 하나는 일정 하나라서 신청 기간·발표·행사가 각각 활동이다
    end_date: date | None            # 종료일(하루면 null)
    start_time: str | None           # 'HH:MM' 시작일의 시각. 세부 일정이 있으면 null
    end_time: str | None
    location: str | None
    alert_kind: str | None           # power|water|network|construction|event|open (시설·행사·개방 소식)
    is_primary: bool = False         # 대표 활동: 공지의 마감일(deadline)이 이 활동의 끝나는 날이고, 공지의 '일정 추가'가 이 활동을 담는다
    buildings: list[BuildingRef]     # 이 활동의 관련 건물(AI 가 활동마다 뽑음. 세부 일정이 있으면 빈 목록 — 건물은 세부 일정마다). 공지의 buildings 와는 따로다
    sessions: list[SessionOut]       # 날짜·건물이 다른 세부 일정(없으면 빈 목록). 활동 하나를 담으면 세부 일정이 모두 일정에 들어간다
    saved: bool | None = None        # 로그인 시: 이 활동을 내 일정에 담았는지
    saved_event_id: int | None = None
    saved_session_ids: list[int] | None = None   # 로그인 시 담은 활동이고 세부 일정이 있으면: 담긴 세부 일정 id (선택창에서 체크해 둔다). 담지 않았거나 세부 일정이 없으면 null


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
    schedule_activity_id: int | None = None   # 공지의 '일정 추가' 버튼이 담는 활동 id: 대표 활동, 없으면 날짜 있는 활동이 하나뿐일 때 그 활동. 없으면 null(활동이 없거나 여럿)
    matches_me: bool | None = None   # 로그인 시: 대상이 정해진 공지 중 내 프로필에 해당하는지(대상이 '전체'인 공지는 false)
    saved: bool | None = None        # 로그인 시: 내 일정에 담았는지
    saved_event_id: int | None = None  # 담았다면 그 일정 id (취소할 때 DELETE /me/events/{id} 에 쓴다)
    is_read: bool | None = None      # 로그인 시: 상세를 열어 본 공지인지 (PUT /posts/{id}/read 로 기록)
    bookmarked: bool | None = None   # 로그인 시: 별표로 저장한 공지인지 (PUT|DELETE /posts/{id}/bookmark)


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
