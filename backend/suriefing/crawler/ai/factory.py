"""AI_PROVIDER(.env)에 따라 분석기를 만든다. LLM 분석기는 실패 시 규칙 기반으로 자동 대체된다."""
from suriefing.crawler.ai.base import Analyzer, FallbackAnalyzer
from suriefing.crawler.ai.claude import ClaudeAnalyzer
from suriefing.crawler.ai.gemini import GeminiAnalyzer
from suriefing.crawler.ai.heuristic import HeuristicAnalyzer
from suriefing.crawler.ai.local_llm import LocalLlmAnalyzer
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger

logger = getLogger(__name__)

PROVIDERS = {'local': LocalLlmAnalyzer, 'claude': ClaudeAnalyzer, 'gemini': GeminiAnalyzer}


def create_analyzer() -> Analyzer:
    provider = settings.ai_provider.lower()
    if provider == 'heuristic':
        return HeuristicAnalyzer()
    if provider not in PROVIDERS:
        raise ValueError(f'알 수 없는 AI_PROVIDER: {provider} (local|claude|gemini|heuristic)')
    analyzer = FallbackAnalyzer(PROVIDERS[provider](), HeuristicAnalyzer())
    logger.info('AI 분석기: %s', analyzer.name)
    return analyzer
