"""Claude 분석기: 요청 형태(스키마/캐시/파라미터)와 실패 시 규칙 기반 대체를 mock 으로 검증한다. 실제 API 는 호출하지 않는다."""
from datetime import date
from types import SimpleNamespace

import pytest

from suriefing.crawler.ai import factory
from suriefing.crawler.ai.base import AnalysisInput, FallbackAnalyzer
from suriefing.crawler.ai.claude import ClaudeAnalyzer
from suriefing.crawler.ai.heuristic import HeuristicAnalyzer
from suriefing.crawler.ai.parsing import AiActivity, AiResult, AiTarget
from suriefing.shared.config import settings
from suriefing.shared.enums import Category, Importance

ITEM = AnalysisInput(channel_key='notice_main', channel_name='통합공지', title='2026-2학기 국가장학금 신청 안내',
                     content='신청 기간: 2026-12-20까지', posted_date=date(2026, 12, 1))


def _result(deadline=date(2026, 12, 20), grades=(3, 4, 9)) -> AiResult:
    """deadline 은 대표 활동(신청)의 끝나는 날이다. AI 는 공지의 마감일을 따로 내지 않는다."""
    apply = AiActivity(title='장학금 신청', start_date=None, end_date=deadline, start_time=None, end_time=None, location=None, alert_kind=None,
                       buildings=[], sessions=[], is_primary=True)
    return AiResult(category=Category.SCHOLARSHIP, importance=Importance.REQUIRED, summary='  장학금   신청 ',
                    target=AiTarget(affiliations=['undergrad'], statuses=[], grades=list(grades), majors=[], dorm_only=False, international_only=False, shuttle_only=False), buildings=[], activities=[apply])


class FakeMessages:
    def __init__(self, parsed):
        self.parsed, self.kwargs = parsed, None

    def parse(self, **kwargs):
        self.kwargs = kwargs
        usage = SimpleNamespace(input_tokens=10, cache_read_input_tokens=0, cache_creation_input_tokens=0, output_tokens=5)
        return SimpleNamespace(parsed_output=self.parsed, stop_reason='end_turn' if self.parsed else 'refusal', usage=usage)


@pytest.fixture
def make_analyzer(monkeypatch):
    def _make(parsed=None, cache=True):
        monkeypatch.setattr(settings, 'anthropic_api_key', 'test-key')
        monkeypatch.setattr(settings, 'ai_prompt_cache', cache)
        a = ClaudeAnalyzer()
        a.client = SimpleNamespace(messages=FakeMessages(parsed or _result()))
        return a
    return _make


def test_요청에_스키마와_캐시가_걸리고_금지된_파라미터는_없다(make_analyzer):
    a = make_analyzer()
    result = a.analyze(ITEM)
    kwargs = a.client.messages.kwargs
    assert kwargs['model'] == 'claude-haiku-5-5'
    assert kwargs['output_format'] is AiResult                    # structured output
    assert kwargs['system'][0]['cache_control'] == {'type': 'ephemeral'}
    assert ITEM.title not in kwargs['system'][0]['text']          # 공지마다 달라지는 값이 캐시 앞부분에 섞이면 안 된다
    assert 'temperature' not in kwargs                            # Haiku 5.5 는 기본값이 아닌 sampling 값을 거부(400)
    assert result.importance == Importance.REQUIRED and result.deadline == date(2026, 12, 20)
    assert result.summary == '장학금 신청' and result.target.grades == [3, 4]  # 공백 정리, 범위 밖 학년(9) 제거


def test_캐시는_기본_꺼짐이고_AI_PROMPT_CACHE로_켠다(make_analyzer):
    assert settings.ai_prompt_cache is False
    a = make_analyzer(cache=False)
    a.analyze(ITEM)
    assert 'cache_control' not in a.client.messages.kwargs['system'][0]


def test_게시일_범위를_벗어난_대표_활동은_버려져_마감일이_없다(make_analyzer):
    r = make_analyzer(_result(deadline=date(2020, 1, 1))).analyze(ITEM)
    assert r.deadline is None and r.activities == []


def test_구조화_응답이_없으면_예외(make_analyzer):
    a = make_analyzer()
    a.client.messages.parsed = None                               # 거절/토큰 초과
    with pytest.raises(ValueError):
        a.analyze(ITEM)


def test_Claude가_실패하면_heuristic으로_대체된다(make_analyzer):
    a = make_analyzer()
    a.client.messages.parsed = None
    assert FallbackAnalyzer(a, HeuristicAnalyzer()).analyze(ITEM).model == 'heuristic'


def test_키가_없으면_heuristic으로_동작한다(monkeypatch):
    monkeypatch.setattr(settings, 'ai_provider', 'claude')
    monkeypatch.setattr(settings, 'anthropic_api_key', '')
    assert isinstance(factory.create_analyzer(), HeuristicAnalyzer)


def test_알_수_없는_provider는_오류(monkeypatch):
    monkeypatch.setattr(settings, 'ai_provider', 'gemini')
    with pytest.raises(ValueError):
        factory.create_analyzer()
