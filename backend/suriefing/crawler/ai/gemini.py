"""Gemini (Google Generative Language API)."""
import httpx

from suriefing.crawler.ai.base import Analyzer, AnalysisInput
from suriefing.crawler.ai.parsing import extract_json, to_analysis
from suriefing.crawler.ai.prompt import SYSTEM_PROMPT, build_user_prompt
from suriefing.shared.config import settings
from suriefing.shared.schemas.ingest import Analysis


class GeminiAnalyzer(Analyzer):
    def __init__(self) -> None:
        if not settings.gemini_api_key:
            raise ValueError('GEMINI_API_KEY가 설정되지 않았습니다.')
        self.name = f'gemini:{settings.gemini_model}'

    def analyze(self, item: AnalysisInput) -> Analysis:
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent'
        res = httpx.post(url, timeout=settings.ai_timeout, headers={'x-goog-api-key': settings.gemini_api_key}, json={
            'systemInstruction': {'parts': [{'text': SYSTEM_PROMPT}]},
            'contents': [{'role': 'user', 'parts': [{'text': build_user_prompt(item)}]}],
            'generationConfig': {'temperature': 0.1, 'responseMimeType': 'application/json'},
        })
        res.raise_for_status()
        text = ''.join(p.get('text', '') for p in res.json()['candidates'][0]['content']['parts'])
        return to_analysis(extract_json(text), item, self.name)
