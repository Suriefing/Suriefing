"""AI_PROVIDER(.env)에 따라 분석기를 만든다. Claude가 실패하거나 키가 없으면 규칙 기반(heuristic)으로 대체된다."""
from suriefing.crawler.ai.base import Analyzer, FallbackAnalyzer
from suriefing.crawler.ai.claude import ClaudeAnalyzer
from suriefing.crawler.ai.heuristic import HeuristicAnalyzer
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger

logger = getLogger(__name__)


def create_analyzer() -> Analyzer:
    provider = settings.ai_provider.lower()
    if provider == 'heuristic':
        return HeuristicAnalyzer()
    if provider != 'claude':
        raise ValueError(f'알 수 없는 AI_PROVIDER: {provider} (claude|heuristic)')
    if not settings.anthropic_api_key:
        logger.warning('ANTHROPIC_API_KEY가 없어 규칙 기반(heuristic) 분석기로 동작합니다.')
        return HeuristicAnalyzer()
    analyzer = FallbackAnalyzer(ClaudeAnalyzer(), HeuristicAnalyzer())
    logger.info('AI 분석기: %s (실패 시 heuristic)', analyzer.name)
    return analyzer
