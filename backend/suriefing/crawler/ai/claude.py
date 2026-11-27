"""Claude (Anthropic Messages API)."""
import httpx

from suriefing.crawler.ai.base import Analyzer, AnalysisInput
from suriefing.crawler.ai.parsing import extract_json, to_analysis
from suriefing.crawler.ai.prompt import SYSTEM_PROMPT, build_user_prompt
from suriefing.shared.config import settings
from suriefing.shared.schemas.ingest import Analysis


class ClaudeAnalyzer(Analyzer):
    def __init__(self) -> None:
        if not settings.anthropic_api_key:
            raise ValueError('ANTHROPIC_API_KEY가 설정되지 않았습니다.')
        self.name = f'claude:{settings.anthropic_model}'

    def analyze(self, item: AnalysisInput) -> Analysis:
        res = httpx.post('https://api.anthropic.com/v1/messages', timeout=settings.ai_timeout, json={
            'model': settings.anthropic_model, 'max_tokens': 800, 'temperature': 0.1, 'system': SYSTEM_PROMPT,
            'messages': [{'role': 'user', 'content': build_user_prompt(item)}],
        }, headers={'x-api-key': settings.anthropic_api_key, 'anthropic-version': '2023-06-01'})
        res.raise_for_status()
        text = ''.join(b.get('text', '') for b in res.json()['content'] if b.get('type') == 'text')
        return to_analysis(extract_json(text), item, self.name)
