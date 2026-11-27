"""AI 분석기 인터페이스. 로컬 LLM / Claude / Gemini / 규칙 기반이 모두 이 인터페이스를 구현한다."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import Analysis

logger = getLogger(__name__)


@dataclass
class AnalysisInput:
    channel_key: str
    channel_name: str
    title: str
    content: str
    posted_date: date
    has_attachment: bool = False


class Analyzer(ABC):
    name: str

    @abstractmethod
    def analyze(self, item: AnalysisInput) -> Analysis:
        """분석 실패 시 예외를 던진다(FallbackAnalyzer가 처리)."""


class FallbackAnalyzer(Analyzer):
    """주 분석기가 실패하면(서버 다운, 응답 형식 오류 등) 규칙 기반으로 대신한다. 크롤링 전체가 멈추지 않게 한다."""

    def __init__(self, primary: Analyzer, fallback: Analyzer) -> None:
        self.primary, self.fallback, self.name = primary, fallback, primary.name

    def analyze(self, item: AnalysisInput) -> Analysis:
        try:
            return self.primary.analyze(item)
        except Exception as e:
            logger.warning('AI 분석 실패 → 규칙 기반으로 대체 [%s] %s: %s', self.primary.name, item.title[:40], e)
            return self.fallback.analyze(item)
