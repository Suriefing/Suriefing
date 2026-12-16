"""크롤러 → API 데이터 입력 규격. 크롤러와 API가 같은 모델을 import해서 쓴다."""
from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator

from suriefing.shared.enums import Category, Importance, MealType


class Target(BaseModel):
    """공지의 대상. 빈 값 = 제한 없음(전체)."""
    affiliations: list[str] = Field(default_factory=list)   # undergrad|grad|staff
    statuses: list[str] = Field(default_factory=list)       # enrolled|leave|graduated (학적). 빈 값 = 제한 없음
    grades: list[int] = Field(default_factory=list)         # 1~4학년, 5=초과학기
    majors: list[str] = Field(default_factory=list)
    dorm_only: bool = False
    international_only: bool = False
    shuttle_only: bool = False


class SessionIn(BaseModel):
    """활동의 세부 일정 한 줄(날짜·시간·건물이 다른 회차). 건물은 공지에 적힌 이름이며 API가 건물 목록과 연결한다."""
    start_date: date
    end_date: date | None = None
    start_time: str | None = None
    end_time: str | None = None
    buildings: list[str] = Field(default_factory=list)
    campus_wide: bool = False                   # 본교 전체
    location: str | None = None                 # 없으면 건물 이름들로 채운다
    label: str | None = None                    # 줄의 제목(차수 '1차'·'2회차', 줄마다 다른 이름). 건물·날짜만으로 구분되면 None


class ActivityIn(BaseModel):
    """공지 안의 활동 하나 = 일정 하나(날짜 또는 기간 하나). 신청 기간·발표·행사는 각각 따로 둔다."""
    title: str                                  # 캘린더용 짧은 일정명
    start_date: date | None = None              # 시작일(마감일만 있는 활동은 None)
    end_date: date | None = None                # 종료일(하루짜리면 None, 마감일만 있으면 마감일)
    start_time: str | None = None               # 'HH:MM' 시작일의 시각
    end_time: str | None = None                 # 종료일의 시각(날짜 하나에 '17:00까지'만 있으면 그 시각)
    location: str | None = None
    alert_kind: str | None = None               # power|water|network|construction|event|open (시설·행사·개방 소식일 때)
    buildings: list[str] = Field(default_factory=list)   # 이 활동의 관련 건물 이름(세부 일정이 있으면 빈 목록 — 건물은 세부 일정마다)
    sessions: list[SessionIn] = Field(default_factory=list)   # 날짜·건물이 다른 세부 일정(없으면 빈 목록)
    is_primary: bool = False                    # 대표 활동(공지당 최대 1개): 끝나는 날이 공지의 마감일이고 '일정 추가'가 담는 활동


def activity_order(a) -> tuple:
    """활동 표시 순서의 기준: 시작일(마감일만 있는 활동은 마감일) → 그 날의 시각. 같으면 원래 순서를 유지한다(sorted 는 안정 정렬).
    ActivityIn 과 PostActivity 행 모두 쓴다."""
    return (a.start_date or a.end_date or date.max, (a.start_time if a.start_date else a.end_time) or '')


class Analysis(BaseModel):
    """AI(또는 규칙 기반) 공지 분석 결과."""
    category: Category = Category.ETC
    importance: Importance = Importance.NORMAL
    summary: str = ''
    deadline: date | None = None                # 대표 활동의 끝나는 날. (대표 활동이 없는 규칙 기반 분석은 직접 뽑은 마감일)
    target: Target = Field(default_factory=Target)
    buildings: list[str] | None = None   # AI 가 뽑은 관련 건물 이름. None 이면 AI 분석이 아니므로 서버가 제목·본문의 이름으로 찾는다
    activities: list[ActivityIn] = Field(default_factory=list)   # 활동별 일정(없으면 빈 목록)
    model: str = 'unknown'

    @model_validator(mode='after')
    def _primary_deadline(self) -> 'Analysis':
        """대표 활동은 공지당 하나(처음 것)만 두고, 공지의 마감일은 그 활동의 끝나는 날(없으면 시작일)로 맞춘다.
        대표 활동이 없으면 deadline 은 그대로 둔다(규칙 기반 분석이 직접 뽑은 값, 또는 대표 활동이 없는 AI 분석의 null)."""
        primary = None
        for a in self.activities:
            if a.is_primary and primary is None and (a.end_date or a.start_date):
                primary = a
            else:
                a.is_primary = False
        if primary:
            self.deadline = primary.end_date or primary.start_date
        self.activities = sorted(self.activities, key=activity_order)      # AI 는 공지에 적힌 순서로 주므로 날짜순으로 다시 놓는다
        return self


class PostIn(BaseModel):
    channel_key: str
    external_id: str
    title: str
    url: str
    author: str | None = None
    content: str = ''
    has_attachment: bool = False
    is_pinned: bool = False
    posted_at: datetime                      # tz 없으면 KST로 간주
    analysis: Analysis | None = None


class PostKey(BaseModel):
    channel_key: str
    external_id: str
    # 아래 셋은 선택. 보내면 다른 게시판에 이미 같은 글(제목·게시일·작성자가 같음)이 있는지도 확인한다(중복 등록 방지)
    title: str | None = None
    author: str | None = None
    posted_at: datetime | None = None


class FilterNewIn(BaseModel):
    items: list[PostKey]


class FilterNewOut(BaseModel):
    new: list[PostKey]


class PostUpsertOut(BaseModel):
    id: int
    created: bool


class MealIn(BaseModel):
    cafeteria_key: str
    cafeteria_name: str
    location: str | None = None
    date: date
    meal_type: MealType
    corner: str = ''
    menu: list[str]
    start_time: str | None = None
    end_time: str | None = None
    price: int | None = None


class MealsIn(BaseModel):
    meals: list[MealIn]


class AcademicEventIn(BaseModel):
    title: str
    start_date: date
    end_date: date | None = None


class AcademicEventsIn(BaseModel):
    events: list[AcademicEventIn]


class CrawlRunIn(BaseModel):
    source: str
    status: str
    fetched: int = 0
    created: int = 0
    error: str | None = None
    started_at: datetime
