"""Claude Haiku 5.5 분석기 (Anthropic SDK). structured output 으로 형식을 강제하고, 시스템 프롬프트는 캐시할 수 있다(AI_PROMPT_CACHE, 기본 꺼짐)."""
import anthropic

from suriefing.crawler.ai.base import Analyzer, AnalysisInput
from suriefing.crawler.ai.parsing import AiResult, to_analysis
from suriefing.crawler.ai.prompt import SYSTEM_PROMPT, build_user_content, build_user_prompt
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import Analysis

logger = getLogger(__name__)


class ClaudeAnalyzer(Analyzer):
    def __init__(self) -> None:
        if not settings.anthropic_api_key:
            raise ValueError('ANTHROPIC_API_KEY가 설정되지 않았습니다.')
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=settings.ai_timeout)
        self.name = f'claude:{settings.anthropic_model}'
        block = {'type': 'text', 'text': SYSTEM_PROMPT}
        if settings.ai_prompt_cache:
            # 캐시 대상은 변하지 않는 시스템 프롬프트 한 덩어리. 공지마다 다른 내용은 user 메시지에만 둔다(앞부분이 같아야 캐시가 맞는다).
            block['cache_control'] = {'type': 'ephemeral'}
        self.system = [block]

    def _parse(self, content):
        return self.client.messages.parse(
            model=settings.anthropic_model, max_tokens=8192, system=self.system, output_format=AiResult,
            output_config={'effort': 'low'},  # 분류·요약 수준의 작업이라 생각을 짧게(비용·속도)
            messages=[{'role': 'user', 'content': content}])

    def analyze(self, item: AnalysisInput) -> Analysis:
        try:
            res = self._parse(build_user_content(item))
        except anthropic.BadRequestError as e:
            if not item.images:
                raise
            # 이미지가 너무 크거나 깨져서 거절되면 이미지 없이 텍스트로 다시 분석한다(규칙 기반으로 떨어지는 것보다 낫다)
            logger.warning('이미지 포함 요청이 거절돼 텍스트만으로 다시 분석 [%s]: %s', item.title[:40], e)
            res = self._parse(build_user_prompt(item))
        usage = res.usage
        logger.debug('토큰 입력=%s 캐시읽기=%s 캐시쓰기=%s 출력=%s', usage.input_tokens, usage.cache_read_input_tokens,
                     usage.cache_creation_input_tokens, usage.output_tokens)
        if res.parsed_output is None:  # 거절(refusal)이나 토큰 초과면 스키마에 맞는 응답이 없다 → 규칙 기반으로 대체
            raise ValueError(f'구조화 응답 없음 (stop_reason={res.stop_reason})')
        return to_analysis(res.parsed_output, item, self.name)
