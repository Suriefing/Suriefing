"""로컬 LLM. OpenAI 호환 /chat/completions (Ollama, llama.cpp server, vLLM, LM Studio 등)."""
import httpx

from suriefing.crawler.ai.base import Analyzer, AnalysisInput
from suriefing.crawler.ai.parsing import extract_json, to_analysis
from suriefing.crawler.ai.prompt import SYSTEM_PROMPT, build_user_prompt
from suriefing.shared.config import settings
from suriefing.shared.schemas.ingest import Analysis


class LocalLlmAnalyzer(Analyzer):
    def __init__(self) -> None:
        self.name = f'local:{settings.local_llm_model}'

    def analyze(self, item: AnalysisInput) -> Analysis:
        headers = {'Authorization': f'Bearer {settings.local_llm_api_key}'} if settings.local_llm_api_key else {}
        res = httpx.post(f'{settings.local_llm_base_url.rstrip("/")}/chat/completions', headers=headers, timeout=settings.ai_timeout, json={
            'model': settings.local_llm_model, 'temperature': 0.1,
            'messages': [{'role': 'system', 'content': SYSTEM_PROMPT}, {'role': 'user', 'content': build_user_prompt(item)}],
        })
        res.raise_for_status()
        return to_analysis(extract_json(res.json()['choices'][0]['message']['content']), item, self.name)
