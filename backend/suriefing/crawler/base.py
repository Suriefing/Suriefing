"""크롤러 소스 인터페이스. 사이트별 파일은 이 클래스 중 하나를 상속한다."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.http import Fetcher


@dataclass
class RawPost:
    """목록 페이지에서 얻은 공지 한 건(본문은 아직 없음)."""
    external_id: str
    title: str
    url: str
    posted_at: datetime
    author: str | None = None
    is_pinned: bool = False
    has_attachment: bool = False
    detail_ref: str | None = None   # 상세 조회에 필요한 값(소스가 자유롭게 사용)
    image_urls: list[str] = field(default_factory=list)   # fetch_body 가 채우는 본문 이미지 주소(AI 이미지 분석용)


class PostSource(ABC):
    """공지 게시판 소스. 파이프라인이 목록 → 신규 판별 → 본문 → AI 분석 → 저장을 수행한다."""
    key: str  # 채널 key (shared/seed/channels.py 와 동일)

    def __init__(self, fetcher: Fetcher) -> None:
        self.fetcher = fetcher

    @abstractmethod
    def list_posts(self) -> list[RawPost]: ...

    @abstractmethod
    def fetch_body(self, post: RawPost) -> str:
        """본문 텍스트. 실패 시 예외."""

    def list_page(self, page: int) -> list[RawPost]:
        """과거 글 일괄 수집(backfill)용: page(1부터)쪽 목록. 페이지 이동을 지원하는 소스만 구현한다."""
        raise NotImplementedError(f'{self.key}: 페이지 이동을 지원하지 않는 소스')


class DataSource(ABC):
    """학식, 학사일정처럼 공지가 아닌 데이터 소스. 직접 API에 입력한다."""
    key: str

    def __init__(self, fetcher: Fetcher) -> None:
        self.fetcher = fetcher

    @abstractmethod
    def run(self, api: ApiClient) -> int:
        """입력한 레코드 수를 반환."""
