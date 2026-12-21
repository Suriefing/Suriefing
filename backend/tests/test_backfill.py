"""과거 공지 일괄 수집(backfill): 네트워크·Anthropic·운영 서버 없이 가짜 객체로 흐름만 검증한다."""
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from suriefing.crawler.backfill import apply as apply_step
from suriefing.crawler.backfill import batch as batch_step
from suriefing.crawler.backfill.scan import collect_range, scan_channel
from suriefing.crawler.backfill.state import State, custom_id
from suriefing.crawler.base import PostSource, RawPost
from suriefing.crawler.ai.parsing import AiResult, AiTarget
from suriefing.shared.enums import Category, Importance
from suriefing.shared.time_utils import KST


def raw(i: int, day: str, pinned: bool = False) -> RawPost:
    y, m, d = map(int, day.split('-'))
    return RawPost(external_id=str(i), title=f'공지 {i}', url=f'https://x/{i}', posted_at=datetime(y, m, d, tzinfo=KST), is_pinned=pinned)


class FakeSource(PostSource):
    """고정 공지 2건이 모든 쪽에 반복되고 일반 글은 쪽마다 2건씩, 최신순."""
    key = 'fake'

    def __init__(self, pages: list[list[RawPost]], pinned: list[RawPost]) -> None:
        super().__init__(fetcher=None)
        self.pages, self.pinned, self.requested = pages, pinned, []

    def list_posts(self): return self.list_page(1)

    def list_page(self, page: int):
        self.requested.append(page)
        return self.pinned + (self.pages[page - 1] if page <= len(self.pages) else [])

    def fetch_body(self, post: RawPost) -> str:
        if post.external_id == '99':
            raise ValueError('본문 없음')
        return f'본문 {post.external_id}'


@pytest.fixture()
def source():
    pinned = [raw(900, '2026-03-01', True), raw(901, '2024-01-01', True)]   # 하나는 기간 안, 하나는 기간 밖
    pages = [[raw(10, '2026-12-05'), raw(9, '2026-12-01')], [raw(8, '2026-06-01'), raw(7, '2026-01-05')], [raw(6, '2025-12-30'), raw(5, '2025-12-01')],
             [raw(4, '2025-06-01')]]
    return FakeSource(pages, pinned)


class FakeApi:
    def __init__(self, existing: set[str] = frozenset()) -> None:
        self.existing, self.saved = set(existing), []

    def filter_new(self, keys):
        return [k for k in keys if k.external_id not in self.existing]

    def upsert_post(self, post):
        self.saved.append(post)
        return SimpleNamespace(created=True)


def test_collect_range_dedupes_pinned_and_stops_at_start(source):
    found, rep = collect_range(source, date(2026, 1, 1), None, max_pages=50)
    assert sorted(p.external_id for p in found) == ['10', '7', '8', '9', '900']   # 고정 900(기간 내) 한 번만, 901(기간 밖)·2025년 글 제외
    assert source.requested == [1, 2, 3]       # 3쪽의 일반 글이 전부 2025년이므로 4쪽은 요청하지 않는다
    assert rep.reached_start and rep.oldest == date(2026, 1, 5) and rep.newest == date(2026, 12, 5)


def test_collect_range_reports_when_max_pages_too_small(source):
    _, rep = collect_range(source, date(2026, 1, 1), None, max_pages=1)
    assert not rep.reached_start               # 끝까지 못 갔다는 신호 → CLI 가 종료 코드 1


def test_scan_skips_existing_and_resumes(source, tmp_path):
    state, api = State(tmp_path / 's.json'), FakeApi(existing={'9'})
    rep = scan_channel(source, api, state, since=date(2026, 1, 1), until=None, max_pages=50, list_only=False, limit=None)
    assert (rep.in_range, rep.existing, rep.new, rep.collected) == (5, 1, 4, 4)
    assert set(state.posts) == {'fake__10', 'fake__8', 'fake__7', 'fake__900'} and state.posts['fake__10']['content'] == '본문 10'
    again = scan_channel(source, api, State(tmp_path / 's.json'), since=date(2026, 1, 1), until=None, max_pages=50, list_only=False, limit=None)
    assert again.collected == 0                # 상태 파일에서 이어하기: 이미 수집한 글은 다시 받지 않는다


def test_scan_list_only_and_limit_and_body_failure(source, tmp_path):
    state = State(tmp_path / 's.json')
    rep = scan_channel(source, FakeApi(), state, since=date(2026, 1, 1), until=None, max_pages=50, list_only=True, limit=None)
    assert rep.new == 5 and not state.posts and not (tmp_path / 's.json').exists()   # 목록만: 아무것도 저장하지 않음
    rep = scan_channel(source, FakeApi(), state, since=date(2026, 1, 1), until=None, max_pages=50, list_only=False, limit=2)
    assert rep.collected == 2
    src = FakeSource([[raw(99, '2026-05-01')]], [])
    rep = scan_channel(src, FakeApi(), State(tmp_path / 't.json'), since=date(2026, 1, 1), until=None, max_pages=5, list_only=False, limit=None)
    assert rep.body_failed == 1                # 본문 실패는 제목만으로 계속 진행(content='')


def test_build_request_matches_analyzer_and_uses_1h_cache(tmp_path):
    post = dict(channel_key='notice_main', external_id='1', title='장학금 안내', content='본문', has_attachment=False,
                posted_at=datetime(2026, 5, 1, tzinfo=KST).isoformat())
    req = batch_step.build_request(custom_id('notice_main', '1'), post)
    p = req['params']
    assert req['custom_id'] == 'notice_main__1'
    assert p['system'][0]['cache_control'] == {'type': 'ephemeral', 'ttl': '1h'}
    assert p['output_config']['effort'] == 'low' and p['output_config']['format']['type'] == 'json_schema'
    assert '제목: 장학금 안내' in p['messages'][0]['content'] and '게시일: 2026-05-01' in p['messages'][0]['content']
    with pytest.raises(ValueError):
        custom_id('x', '한글:id')              # custom_id 규칙(영문·숫자·_-) 위반


def test_select_for_submit_mixes_channels_and_limits(tmp_path):
    state = State(tmp_path / 's.json')
    for ch, n in (('a', 3), ('b', 1), ('c', 2)):
        for i in range(n):
            state.posts[f'{ch}__{i}'] = dict(channel_key=ch, status='collected')
    state.posts['a__done'] = dict(channel_key='a', status='saved')
    assert batch_step.select_for_submit(state, 4) == ['a__0', 'b__0', 'c__0', 'a__1']   # 채널을 번갈아, 저장된 글은 제외
    assert len(batch_step.select_for_submit(state, None)) == 6


def _result(cid, *, text=None, rtype='succeeded', stop='end_turn'):
    usage = SimpleNamespace(input_tokens=100, output_tokens=20, cache_read_input_tokens=80, cache_creation_input_tokens=0)
    msg = SimpleNamespace(usage=usage, stop_reason=stop, content=[SimpleNamespace(type='text', text=text)] if text is not None else [])
    res = SimpleNamespace(type=rtype, message=msg, error=SimpleNamespace(error=SimpleNamespace(message='서버 오류')))
    return SimpleNamespace(custom_id=cid, result=res)


def test_process_results_handles_success_and_failures(tmp_path):
    state = State(tmp_path / 's.json')
    for i in range(4):
        state.posts[f'c__{i}'] = dict(channel_key='c', external_id=str(i), title='t', content='', has_attachment=False,
                                      posted_at=datetime(2026, 5, 1, tzinfo=KST).isoformat(), status='submitted', analysis=None, error=None)
    ok = AiResult(category=Category.ETC, importance=Importance.NORMAL, summary='  요약   입니다 ',
                  target=AiTarget(affiliations=[], statuses=[], grades=[], majors=[], dorm_only=False, international_only=False, shuttle_only=False), buildings=[], activities=[]).model_dump_json()
    results = [_result('c__0', text=ok), _result('c__1', text='{깨진 json'), _result('c__2', rtype='errored'), _result('c__3', text='', stop='refusal'),
               _result('c__unknown', text=ok)]
    client = SimpleNamespace(messages=SimpleNamespace(batches=SimpleNamespace(results=lambda bid: iter(results))))
    usage = batch_step._process_results(state, client, 'b1')
    p = state.posts
    assert p['c__0']['status'] == 'analyzed' and p['c__0']['analysis']['summary'] == '요약 입니다'
    assert p['c__1']['status'] == 'failed' and '스키마' in p['c__1']['error']
    assert p['c__2']['status'] == 'failed' and 'errored' in p['c__2']['error']
    assert p['c__3']['status'] == 'failed'
    # 응답이 온(succeeded) 3건(정상·깨진 JSON·거절)은 파싱 실패여도 과금되므로 토큰을 합산하고, errored 와 모르는 id 는 제외한다
    assert usage['input_tokens'] == 300 and usage['cache_read_input_tokens'] == 240


def test_save_analyzed_oldest_first_and_never_updates_existing(tmp_path):
    state = State(tmp_path / 's.json')
    analysis = dict(category='기타', importance='normal', summary='요약', deadline=None, target={}, model='claude:x')
    for i, day in ((1, '2026-05-02'), (2, '2026-03-01'), (3, '2026-04-01')):
        state.posts[f'c__{i}'] = dict(channel_key='c', external_id=str(i), title=f't{i}', url='u', author=None, content='', has_attachment=False,
                                      is_pinned=False, posted_at=datetime.fromisoformat(f'{day}T00:00:00+09:00').isoformat(), status='analyzed',
                                      analysis=analysis, error=None)
    api = FakeApi(existing={'3'})              # 3번은 그 사이 일반 크롤러가 이미 넣었다
    assert apply_step.save_analyzed(state, api) == (2, 1, 0)
    assert [p.external_id for p in api.saved] == ['2', '1']          # 오래된 글부터, 이미 있는 글은 건드리지 않음
    assert state.posts['c__3']['status'] == 'skipped' and state.posts['c__1']['status'] == 'saved'
    assert State(tmp_path / 's.json').posts['c__1']['status'] == 'saved'   # 파일에도 기록됨


def test_include_existing_이미_있는_글도_다시_수집하고_덮어쓴다(source, tmp_path):
    path = tmp_path / 's.json'
    state, api = State(path), FakeApi(existing={'9', '10'})
    kw = dict(since=date(2026, 1, 1), until=None, max_pages=50, list_only=False, limit=None)
    scan_channel(source, api, state, **kw)
    assert 'fake__9' not in state.posts                                     # 기본: 이미 있는 글은 건드리지 않음
    rep = scan_channel(source, api, state, include_existing=True, **kw)
    assert rep.collected == 5 and state.posts['fake__9']['overwrite'] is True   # 예전에 일반 백필로 모은 글도 다시 수집
    assert scan_channel(source, api, state, include_existing=True, **kw).collected == 0   # 덮어쓰기로 모은 글은 이어하기로 건너뜀
    for p in state.posts.values():
        p.update(status='analyzed', analysis=dict(category='기타', importance='normal', summary='요약', target={}, model='m'))
    assert apply_step.save_analyzed(state, api) == (5, 0, 0)               # 이미 있는 9·10 도 건너뛰지 않고 저장(upsert=덮어쓰기)


def test_only_missing_운영에는_있고_상태_파일에는_없는_글만_수집한다(source, tmp_path):
    state, api = State(tmp_path / 's.json'), FakeApi(existing={'9', '10', '8'})            # 운영에는 8·9·10 이 있고, 7·900 은 아직 없음
    kw = dict(since=date(2026, 1, 1), until=None, max_pages=50, list_only=False, limit=None)
    state.posts['fake__8'] = dict(channel_key='fake', external_id='8', status='saved', overwrite=False)   # 8 은 이미 로컬에 있음
    rep = scan_channel(source, api, state, only_missing=True, **kw)
    assert sorted(k for k in state.posts if k != 'fake__8') == ['fake__10', 'fake__9']     # 새 글(7·900)은 이 모드의 대상이 아니다
    assert rep.collected == 2 and rep.local_have == 1 and state.posts['fake__9']['overwrite'] is True and state.posts['fake__9']['status'] == 'collected'
    assert state.posts['fake__8']['status'] == 'saved'                                    # 이미 있는 글은 건드리지 않는다
    assert scan_channel(source, api, state, only_missing=True, **kw).collected == 0       # 이어하기


def test_analyze_direct_배치없이_바로_분석한다(tmp_path):
    state = State(tmp_path / 's.json')
    for i in range(3):
        state.posts[f'c__{i}'] = dict(channel_key='c', external_id=str(i), title='t', content='', has_attachment=False,
                                      posted_at=datetime(2026, 5, 1, tzinfo=KST).isoformat(), status='collected', analysis=None, error=None)
    ok = AiResult(category=Category.ETC, importance=Importance.NORMAL, summary='요약',
                  target=AiTarget(affiliations=[], statuses=[], grades=[], majors=[], dorm_only=False, international_only=False, shuttle_only=False), buildings=[], activities=[]).model_dump_json()
    calls = []

    def create(**kw):
        calls.append(kw)
        if len(calls) == 2:
            raise RuntimeError('서버 오류')
        return _result('x', text=ok).result.message

    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    usage = batch_step.analyze_direct(state, client, list(state.posts), workers=1)
    assert sorted(p['status'] for p in state.posts.values()) == ['analyzed', 'analyzed', 'failed']   # 한 건 실패가 전체를 멈추지 않는다
    assert calls[0]['system'][0]['cache_control']['ttl'] == '1h' and calls[0]['model'] == 'claude-haiku-5-5'
    assert usage['input_tokens'] == 200 and state.batches[0]['done'] and state.batches[0]['usage']['input_tokens'] == 200


def test_reanalyze_본문은_그대로_두고_분석만_다시_하도록_되돌린다(tmp_path):
    state = State(tmp_path / 'state.json')
    state.posts = {
        'a__1': dict(channel_key='a', external_id='1', title='t1', content='본문1', posted_at='2026-12-01T09:00:00+09:00', status='saved', analysis={'x': 1}, batch_id='b', error=None, overwrite=False),
        'a__2': dict(channel_key='a', external_id='2', title='t2', content='본문2', posted_at='2026-12-02T09:00:00+09:00', status='failed', analysis=None, batch_id=None, error='e', overwrite=False),
        'b__3': dict(channel_key='b', external_id='3', title='t3', content='본문3', posted_at='2026-12-03T09:00:00+09:00', status='saved', analysis={'x': 1}, batch_id='b', error=None, overwrite=False),
        'b__4': dict(channel_key='b', external_id='4', title='t4', content='본문4', posted_at='2026-12-04T09:00:00+09:00', status='collected', analysis=None, batch_id=None, error=None, overwrite=False),
    }
    assert state.reset_for_reanalysis(['a']) == 2                                   # 채널 a 의 saved·failed 만
    a1, a2, b3 = state.posts['a__1'], state.posts['a__2'], state.posts['b__3']
    assert a1['status'] == a2['status'] == 'collected' and a1['analysis'] is None and a1['overwrite'] is True and a2['error'] is None
    assert a1['content'] == '본문1' and b3['status'] == 'saved'                      # 본문 유지, 다른 채널은 그대로
    assert state.reset_for_reanalysis(None, limit=1) == 1                           # 최신 글 1건: b__3(12-03)
    assert state.posts['b__3']['status'] == 'collected' and state.posts['b__4']['overwrite'] is False   # 이미 collected 인 글은 대상이 아니다
    assert batch_step.select_for_submit(state, None).__len__() == 4


def test_save_analyzed_덮어쓰기_글만_동시에_저장하고_새_글은_차례로_저장한다(tmp_path):
    import threading
    import time as _time

    class SlowApi(FakeApi):
        """동시에 몇 건이 처리 중인지 센다. 7번 글은 저장에 실패한다."""
        def __init__(self, existing):
            super().__init__(existing)
            self.lock, self.active, self.peak = threading.Lock(), 0, 0

        def upsert_post(self, post):
            with self.lock:
                self.active += 1
                self.peak = max(self.peak, self.active)
            _time.sleep(0.05)
            with self.lock:
                self.active -= 1
            if post.external_id == '7':
                raise RuntimeError('서버 오류')
            return super().upsert_post(post)

    state = State(tmp_path / 's.json')
    analysis = dict(category='기타', importance='normal', summary='요약', deadline=None, target={}, model='claude:x')
    for i in range(1, 9):                      # 1~6: 덮어쓰기(이미 운영에 있음), 7·8: 덮어쓰기 아님(8 은 새 글)
        state.posts[f'c__{i}'] = dict(channel_key='c', external_id=str(i), title=f't{i}', url='u', author=None, content='', has_attachment=False,
                                      is_pinned=False, posted_at=datetime.fromisoformat(f'2026-03-0{i}T00:00:00+09:00').isoformat(), status='analyzed',
                                      analysis=analysis, error=None, overwrite=i <= 6)
    api = SlowApi(existing={'1', '2', '3', '4', '5', '6'})
    assert apply_step.save_analyzed(state, api, workers=4) == (7, 0, 1)
    saved = [p.external_id for p in api.saved]
    assert api.peak <= 4 and api.peak >= 2                                  # 덮어쓰기 글은 동시에 처리된다
    assert sorted(saved) == ['1', '2', '3', '4', '5', '6', '8'] and state.posts['c__7']['status'] == 'analyzed'   # 7번은 실패해도 나머지는 저장, 7번은 재시도 대상으로 남음
    assert state.posts['c__7']['error'].startswith('저장 실패') and state.posts['c__8']['status'] == 'saved'
    # workers=1(기본)이면 예전처럼 전부 차례로
    state2 = State(tmp_path / 's2.json')
    state2.posts = {k: dict(v, status='analyzed', error=None) for k, v in state.posts.items()}
    api2 = SlowApi(existing={'1', '2', '3', '4', '5', '6'})
    apply_step.save_analyzed(state2, api2)
    assert api2.peak == 1 and [p.external_id for p in api2.saved] == ['1', '2', '3', '4', '5', '6', '8']


# ── 본문 이미지 ─────────────────────────────────────
class _ImgFetcher:
    PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 20_000

    def __init__(self):
        self.got = []

    def get(self, url, **kw):
        self.got.append(url)
        return SimpleNamespace(content=self.PNG)


def _post_with_images(urls):
    return dict(channel_key='notice_main', external_id='1', title='입사', content='', has_attachment=False, image_urls=urls,
                posted_at=datetime(2026, 5, 1, tzinfo=KST).isoformat(), status='collected', analysis=None, error=None)


def test_build_request는_이미지가_있으면_이미지_블록을_넣는다():
    from suriefing.crawler.images import collect_images
    imgs = collect_images(_ImgFetcher(), ['u/1.png', 'u/2.png'])
    p = batch_step.build_request('c', _post_with_images([]), imgs)['params']
    assert [b['type'] for b in p['messages'][0]['content']] == ['image', 'image', 'text']
    assert isinstance(batch_step.build_request('c', _post_with_images([]))['params']['messages'][0]['content'], str)


def test_scan은_이미지_주소를_상태에_저장한다(tmp_path):
    class Src(FakeSource):
        def fetch_body(self, post):
            post.image_urls = ['https://x/a.png']
            return '본문'
    src = Src([[raw(1, '2026-05-01')], []], [])
    state = State(tmp_path / 's.json')
    scan_channel(src, SimpleNamespace(filter_new=lambda keys: keys), state, since=date(2026, 1, 1), until=None, max_pages=5, list_only=False, limit=None)
    assert [p['image_urls'] for p in state.posts.values()] == [['https://x/a.png']]


def test_submit은_fetcher가_있을_때만_이미지를_내려받고_용량이_차면_배치를_나눈다(tmp_path, monkeypatch):
    sent = []
    client = SimpleNamespace(messages=SimpleNamespace(batches=SimpleNamespace(
        create=lambda requests: sent.append(requests) or SimpleNamespace(id=f'b{len(sent)}'))))
    state = State(tmp_path / 's.json')
    for i in range(3):
        state.posts[f'c__{i}'] = _post_with_images(['u/1.png'])
    f = _ImgFetcher()
    batch_step.submit(state, client, list(state.posts))                                   # fetcher 없음(--no-images)
    assert f.got == [] and len(sent) == 1 and isinstance(sent[0][0]['params']['messages'][0]['content'], str)
    for p in state.posts.values():
        p['status'] = 'collected'
    sent.clear()
    import json
    from suriefing.crawler.images import collect_images
    one = len(json.dumps(batch_step.build_request('c', state.posts['c__0'], collect_images(f, ['u/1.png']))['params'], ensure_ascii=False, default=str))
    f.got.clear()
    monkeypatch.setattr(batch_step, 'BATCH_MAX_BYTES', int(one * 2.5))                  # 요청 둘까지만 담기는 크기
    batch_step.submit(state, client, list(state.posts), f)
    assert len(f.got) == 3 and len(sent) == 2 and [len(s) for s in sent] == [2, 1]
    assert [b['type'] for b in sent[0][0]['params']['messages'][0]['content']] == ['image', 'text']


def test_analyze_direct는_이미지가_거절되면_텍스트만으로_다시_보낸다(tmp_path):
    import anthropic
    import httpx
    state = State(tmp_path / 's.json')
    state.posts['c__0'] = _post_with_images(['u/1.png'])
    ok = AiResult(category=Category.ETC, importance=Importance.NORMAL, summary='요약',
                  target=AiTarget(affiliations=[], statuses=[], grades=[], majors=[], dorm_only=False, international_only=False, shuttle_only=False), buildings=[], activities=[]).model_dump_json()
    calls = []

    def create(**kw):
        calls.append(kw['messages'][0]['content'])
        if not isinstance(calls[-1], str):
            raise anthropic.BadRequestError('bad image', response=httpx.Response(400, request=httpx.Request('POST', 'https://a')), body=None)
        return _result('x', text=ok).result.message

    batch_step.analyze_direct(state, SimpleNamespace(messages=SimpleNamespace(create=create)), ['c__0'], workers=1, fetcher=_ImgFetcher())
    assert state.posts['c__0']['status'] == 'analyzed' and len(calls) == 2 and isinstance(calls[1], str)
