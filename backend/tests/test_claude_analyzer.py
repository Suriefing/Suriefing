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
    assert type(settings).model_fields['ai_prompt_cache'].default is False      # 기본값(.env 로 켜 둔 값과 무관)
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


# ── 본문 이미지 분석 ─────────────────────────────────
PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 20_000
JPG = b'\xff\xd8\xff\xe0' + b'0' * 20_000


def _item_with_images(n=2):
    from suriefing.crawler.ai.base import AiImage
    return AnalysisInput(channel_key='dorm', channel_name='기숙사 공지', title='입사 신청', content='', posted_date=date(2026, 12, 1),
                         images=[AiImage('image/png', 'QUJD')] * n)


def test_이미지가_있으면_이미지_블록과_텍스트를_함께_보낸다(make_analyzer):
    a = make_analyzer()
    a.analyze(_item_with_images(2))
    content = a.client.messages.kwargs['messages'][0]['content']
    assert [b['type'] for b in content] == ['image', 'image', 'text']
    assert content[0]['source'] == {'type': 'base64', 'media_type': 'image/png', 'data': 'QUJD'}
    a.analyze(ITEM)
    assert isinstance(a.client.messages.kwargs['messages'][0]['content'], str)      # 이미지가 없으면 예전처럼 문자열


def test_이미지_요청이_거절되면_텍스트만으로_다시_분석한다(make_analyzer):
    import anthropic
    import httpx
    a = make_analyzer()
    calls = []

    def parse(**kwargs):
        calls.append(kwargs['messages'][0]['content'])
        if not isinstance(calls[-1], str):
            req = httpx.Request('POST', 'https://api.anthropic.com/v1/messages')
            raise anthropic.BadRequestError('image too large', response=httpx.Response(400, request=req), body=None)
        return SimpleNamespace(parsed_output=_result(), stop_reason='end_turn',
                               usage=SimpleNamespace(input_tokens=1, cache_read_input_tokens=0, cache_creation_input_tokens=0, output_tokens=1))
    a.client.messages.parse = parse
    assert a.analyze(_item_with_images(1)).importance == Importance.REQUIRED
    assert len(calls) == 2 and not isinstance(calls[0], str) and isinstance(calls[1], str)


class _Img:
    def __init__(self, data):
        self.content = data


class _ImgFetcher:
    def __init__(self, files):
        self.files, self.got = files, []

    def get(self, url, **kw):
        self.got.append(url)
        if url not in self.files:
            raise RuntimeError('404')
        return _Img(self.files[url])


def test_본문에서_이미지_주소를_절대_주소로_뽑는다():
    from suriefing.crawler.images import extract_image_urls
    html = '<div><img src="/up/a.png"><img src="https://x/b.jpg"><img src="/up/a.png"><img src="data:image/png;base64,AA"><img></div>'
    assert extract_image_urls(html, 'https://www.suwon.ac.kr/index.html?menuno=1') == ['https://www.suwon.ac.kr/up/a.png', 'https://x/b.jpg']


def test_이미지_수집은_형식과_크기를_거르고_장수_제한은_0이면_없다(monkeypatch):
    from suriefing.crawler.images import collect_images
    files = {'u/1.png': PNG, 'u/2.jpg': JPG, 'u/icon.png': b'\x89PNG\r\n\x1a\n' + b'0' * 100, 'u/bad.png': b'<html>not image</html>' * 1000, 'u/3.png': PNG}
    urls = ['u/1.png', 'u/icon.png', 'u/missing.png', 'u/bad.png', 'u/2.jpg', 'u/3.png']
    monkeypatch.setattr(settings, 'ai_max_images', 0)
    got = collect_images(_ImgFetcher(files), urls)
    assert [i.media_type for i in got] == ['image/png', 'image/jpeg', 'image/png']      # 아이콘·실패·잘못된 형식은 건너뛰고 나머지는 모두 쓴다
    monkeypatch.setattr(settings, 'ai_max_images', 2)
    f = _ImgFetcher(files)
    assert len(collect_images(f, urls)) == 2 and 'u/3.png' not in f.got                 # 제한에 닿으면 더 받지 않는다
    monkeypatch.setattr(settings, 'ai_use_images', False)
    assert collect_images(_ImgFetcher(files), urls) == []


def test_파이프라인이_이미지를_분석에_넘긴다(monkeypatch):
    from datetime import datetime
    from suriefing.crawler import pipeline
    from suriefing.crawler.base import PostSource, RawPost
    from suriefing.shared.time_utils import KST
    seen = {}

    class Src(PostSource):
        key = 'dorm'

        def list_posts(self):
            return [RawPost('1', '입사 신청', 'https://x/1', datetime(2026, 12, 21, 9, tzinfo=KST))]

        def fetch_body(self, post):
            post.image_urls = ['u/1.png']
            return ''

    class Api:
        def filter_new(self, keys):
            return keys

        def upsert_post(self, post):
            return SimpleNamespace(created=True)

    class An:
        def analyze(self, item):
            seen['n'] = len(item.images)
            return HeuristicAnalyzer().analyze(item)

    monkeypatch.setattr(settings, 'ai_max_images', 0)
    pipeline.run_post_source(Src(_ImgFetcher({'u/1.png': PNG})), Api(), An())
    assert seen['n'] == 1
