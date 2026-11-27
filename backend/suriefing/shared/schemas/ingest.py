"""크롤러 → API 데이터 입력 규격. 크롤러와 API가 같은 모델을 import해서 쓴다."""
from datetime import date, datetime

from pydantic import BaseModel, Field

from suriefing.shared.enums import Category, Importance, MealType


class Target(BaseModel):
    """공지의 대상. 빈 값 = 제한 없음(전체)."""
    affiliations: list[str] = Field(default_factory=list)   # undergrad|grad|staff
    grades: list[int] = Field(default_factory=list)
    majors: list[str] = Field(default_factory=list)
    dorm_only: bool = False
    international_only: bool = False


class Analysis(BaseModel):
    """AI(또는 규칙 기반) 공지 분석 결과."""
    category: Category = Category.ETC
    importance: Importance = Importance.NORMAL
    summary: str = ''
    deadline: date | None = None
    target: Target = Field(default_factory=Target)
    model: str = 'unknown'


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
