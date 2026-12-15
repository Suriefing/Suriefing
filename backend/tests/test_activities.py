"""공지 안의 활동별 일정: AI 결과 정리 → 저장 → 활동별로 일정 담기 → 달력(신청/활동 두 줄) → 알림."""
from datetime import date, timedelta

from suriefing.api.services import push_sender
from suriefing.crawler.ai.base import AnalysisInput
from suriefing.crawler.ai.parsing import AiActivity, AiResult, AiSession, AiTarget, to_analysis
from suriefing.shared.enums import Category, Importance
from suriefing.shared.models import PushSubscription
from suriefing.shared.time_utils import today_kst

POSTED = date(2026, 12, 1)
ITEM = AnalysisInput(channel_key='notice_main', channel_name='통합공지', title='특강 안내', content='', posted_date=POSTED)


def _act(**kw) -> AiActivity:
    base = dict(title='진로 특강', start_date=None, end_date=None,
                start_time=None, end_time=None, location=None, alert_kind=None, sessions=[])
    return AiActivity(**{**base, **kw})


def _analysis(acts, deadline=None):
    r = AiResult(category=Category.EVENT, importance=Importance.RECOMMENDED, summary='요약', deadline=deadline, activities=acts,
                 target=AiTarget(affiliations=[], statuses=[], grades=[], majors=[], dorm_only=False, international_only=False, shuttle_only=False))
    return to_analysis(r, ITEM, 'test')


def test_AI_활동_결과를_정리한다():
    a = _analysis([
        _act(title='  진로   특강 ', start_date=date(2026, 12, 15), start_time='14:00', end_time='25:00', location=' 미래혁신관  111호 '),
        _act(title='날짜 없음'),                                                         # 날짜가 없으면 버림
        _act(title='연도 착각', start_date=date(2020, 1, 1)),                            # 범위 밖 날짜만 있으면 버림
        _act(title='뒤집힌 기간', start_date=date(2026, 12, 9), end_date=date(2026, 12, 5)),
    ], deadline=date(2026, 12, 10))
    assert [x.title for x in a.activities] == ['진로 특강', '뒤집힌 기간']
    first = a.activities[0]
    assert first.start_time == '14:00' and first.end_time is None and first.location == '미래혁신관 111호'   # 잘못된 시간 제거, 공백 정리
    assert a.activities[1].end_date is None                                                                # 시작보다 빠른 종료일은 버림
    assert a.deadline == date(2026, 12, 10)


def _post_with_activities(client, internal):
    """신청 기간, 행사 일시가 각각 활동이다."""
    t = today_kst()
    acts = [dict(title='진로 특강 신청', start_date=t.isoformat(), end_date=(t + timedelta(days=2)).isoformat(), start_time='09:00', end_time='17:00'),
            dict(title='진로 특강', start_date=(t + timedelta(days=5)).isoformat(), start_time='14:00', end_time='16:00', location='미래혁신관 111호'),
            dict(title='이력서 클리닉 신청', start_date=(t + timedelta(days=3)).isoformat(), start_time='17:00')]
    body = dict(channel_key='dorm', external_id='9', title='취업 프로그램', url='https://x/9', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='기숙사', importance='recommended', summary='요약', target=dict(), model='t', activities=acts))
    return client.post('/internal/posts', json=body, headers=internal).json()['id']


def test_활동별로_일정에_담고_달력에_각각_나온다(client, internal, auth):
    pid = _post_with_activities(client, internal)
    detail = client.get(f'/posts/{pid}', headers=auth).json()
    a1, a2, a3 = detail['activities']
    assert [a['title'] for a in detail['activities']] == ['진로 특강 신청', '진로 특강', '이력서 클리닉 신청'] and a1['saved'] is False
    assert 'apply_start' not in a1                                                                    # 신청 칸은 없다. 신청도 하나의 활동

    r = client.post('/me/events', json={'activity_id': a1['id']}, headers=auth)
    assert r.status_code == 201
    assert client.post('/me/events', json={'activity_id': a1['id']}, headers=auth).status_code == 200   # 멱등
    assert client.post('/me/events', json={'activity_id': a2['id']}, headers=auth).status_code == 201   # 같은 공지의 다른 활동도 담긴다
    assert client.post('/me/events', json={'activity_id': 9999}, headers=auth).status_code == 404

    detail = client.get(f'/posts/{pid}', headers=auth).json()
    assert [a['saved'] for a in detail['activities']] == [True, True, False] and detail['saved'] is True

    t = today_kst()
    mine = [e for e in client.get('/schedule/upcoming', headers=auth).json() if e['kind'] == 'mine']
    by_act = {e['activity_id']: e for e in mine}
    assert set(by_act) == {a1['id'], a2['id']}
    assert by_act[a2['id']]['title'] == '진로 특강' and by_act[a2['id']]['start_time'] == '14:00' and by_act[a2['id']]['location'] == '미래혁신관 111호'
    assert by_act[a1['id']]['title'] == '진로 특강 신청' and by_act[a1['id']]['end_date'] == (t + timedelta(days=2)).isoformat()
    assert 'phase' not in by_act[a1['id']]

    month = client.get('/schedule/month', params={'year': t.year, 'month': t.month}, headers=auth).json()['events']
    assert len([e for e in month if e['activity_id'] == a1['id']]) >= 1

    assert client.delete(f"/me/events/{r.json()['id']}", headers=auth).status_code == 204
    assert all(e['activity_id'] != a1['id'] for e in client.get('/schedule/upcoming', headers=auth).json())
    assert client.get(f'/posts/{pid}', headers=auth).json()['activities'][0]['saved'] is False


def test_재분석해도_활동_id가_유지된다(client, internal, auth):
    pid = _post_with_activities(client, internal)
    ids = [a['id'] for a in client.get(f'/posts/{pid}').json()['activities']]
    t = today_kst()
    body = dict(channel_key='dorm', external_id='9', title='취업 프로그램', url='https://x/9', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(summary='요약', model='t2', activities=[dict(title='진로 특강(수정)', start_date=t.isoformat())]))
    client.post('/internal/posts', json=body, headers=internal)
    acts = client.get(f'/posts/{pid}').json()['activities']
    assert [(a['id'], a['title']) for a in acts] == [(ids[0], '진로 특강(수정)')]


def test_기간_일정은_시작과_끝을_각각_알린다(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **p: sent.append(p['title'] + '|' + p['body']) or 1)
    from suriefing.shared.database import SessionLocal
    with SessionLocal() as db:
        db.add(PushSubscription(user_id=1, endpoint='https://e/1', p256dh='x', auth='y'))
        db.commit()
    t = today_kst()
    body = dict(channel_key='dorm', external_id='5', title='행사', url='https://x/5', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(summary='s', model='t', activities=[
                    dict(title='워크숍 신청', start_date=(t - timedelta(days=2)).isoformat(), end_date=(t + timedelta(days=1)).isoformat(), end_time='17:00'),
                    dict(title='워크숍', start_date=(t + timedelta(days=3)).isoformat())]))
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    for a in client.get(f'/posts/{pid}').json()['activities']:
        client.post('/me/events', json={'activity_id': a['id']}, headers=auth)
    client.post('/internal/reminders/run', headers=internal)
    assert any(s.startswith('[D-1] 워크숍 신청') and '끝나기 1일 전' in s for s in sent)      # 신청 기간이 끝나는 날(마감) 알림
    assert any(s.startswith('[D-3] 워크숍|') and '시작되기 3일 전' in s for s in sent)         # 행사 시작 알림
    assert not any(s.startswith('[D-3] 워크숍 신청') for s in sent)                         # 이미 시작한 신청 기간은 시작 알림 없음


# ── 신청 시각 / 세부 일정(건물별 단수) / 건물 소식 / 한 줄 삭제 ─────────────────

def _sess(**kw) -> AiSession:
    return AiSession(**{**dict(start_date=None, end_date=None, start_time=None, end_time=None, buildings=[], campus_wide=False), **kw})


def test_기간과_시각을_보존한다():
    a = _analysis([_act(title='전공 신청', start_date=date(2026, 12, 2), end_date=date(2026, 12, 6), start_time='09:00', end_time='17:00')])
    x = a.activities[0]
    assert (x.start_date, x.end_date, x.start_time, x.end_time) == (date(2026, 12, 2), date(2026, 12, 6), '09:00', '17:00')


def test_세부_일정이_있으면_활동_날짜를_세부_일정에서_구하고_시각은_비운다():
    a = _analysis([_act(title='정전', alert_kind='power', start_time='07:00', sessions=[
        _sess(start_date=date(2026, 12, 19), start_time='07:00', end_time='18:00', campus_wide=True),
        _sess(start_date=date(2026, 12, 20), start_time='15:00', end_time='20:00', campus_wide=True),
        _sess(start_date=date(2020, 1, 1))])])                       # 범위 밖 세부 일정은 버림
    x = a.activities[0]
    assert len(x.sessions) == 2 and x.sessions[0].location == '본교 전체'
    assert (x.start_date, x.end_date, x.start_time, x.end_time, x.alert_kind) == (date(2026, 12, 19), date(2026, 12, 20), None, None, 'power')


def test_건물_정보가_없는_한_줄짜리_세부_일정은_활동에_합친다():
    a = _analysis([_act(title='특강', sessions=[_sess(start_date=date(2026, 12, 15), start_time='14:00', end_time='16:00')])])
    x = a.activities[0]
    assert x.sessions == [] and x.start_date == date(2026, 12, 15) and x.start_time == '14:00'


def _water_post(client, internal):
    t = today_kst()
    d = lambda n: (t + timedelta(days=n)).isoformat()      # noqa: E731
    sessions = [dict(start_date=d(-1), end_date=d(1), start_time='09:00', end_time='18:00', buildings=['2 공학관', '다자인앤아트대학', '없는건물'], location='2 공학관, 다자인앤아트대학, 없는건물'),
                dict(start_date=d(3), end_date=d(4), buildings=['중앙도서관']),
                dict(start_date=d(5), campus_wide=True, location='본교 전체')]
    body = dict(channel_key='notice_main', external_id='w1', title='물탱크 청소 안내', url='https://x/w1', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='시설·안전', summary='단수', model='t', activities=[dict(title='물탱크 청소 단수', alert_kind='water', sessions=sessions,
                                                                                         start_date=d(-1), end_date=d(5))]))
    return client.post('/internal/posts', json=body, headers=internal).json()['id']


def test_세부_일정의_건물_이름을_건물과_연결한다(client, internal):
    pid = _water_post(client, internal)
    act = client.get(f'/posts/{pid}').json()['activities'][0]
    first = act['sessions'][0]
    assert sorted(b['name'] for b in first['buildings']) == ['디자인앤아트대학', '제2공학관']       # 띄어쓰기·오타 별칭 매칭, 목록에 없는 건물은 제외
    assert first['location'] == '2 공학관, 다자인앤아트대학, 없는건물'                              # 원문은 보존
    assert act['sessions'][2]['campus_wide'] is True and act['sessions'][2]['buildings'] == [] and act['alert_kind'] == 'water'


def test_건물_소식과_캠퍼스_소식을_보여준다(client, internal):
    _water_post(client, internal)
    buildings = {b['name']: b for b in client.get('/buildings').json()}
    eng2 = buildings['제2공학관']['alerts']
    assert len(eng2) == 1 and eng2[0]['kind'] == 'water' and eng2[0]['active'] is True and eng2[0]['activity_title'] == '물탱크 청소 단수'
    lib = buildings['중앙도서관']['alerts']
    assert len(lib) == 1 and lib[0]['active'] is False                       # 아직 시작 전: 다가오는 소식
    assert buildings['학생회관']['alerts'] == []
    campus = client.get('/campus/alerts').json()
    assert len(campus) == 1 and campus[0]['kind'] == 'water' and campus[0]['location'] == '본교 전체'


def test_소식은_활동의_장소에_있는_건물에만_붙는다(client, internal):
    t = today_kst()
    body = dict(channel_key='notice_main', external_id='638', title='뉴스레터', url='https://x/638', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                content='지능형SW융합대학 6.8%, 인문사회융합대학 33.3% 미래혁신관 2층 로비에서 전시',
                analysis=dict(summary='s', model='t', activities=[
                    dict(title='아카이브 갤러리', start_date=(t + timedelta(days=2)).isoformat(), end_date=(t + timedelta(days=9)).isoformat(),
                         location='미래혁신관 2층 로비', alert_kind='event'),
                    dict(title='지도교수 세미나', start_date=(t + timedelta(days=1)).isoformat(), start_time='16:00', location='인문사회융합대학 103호'),
                    dict(title='온라인 강의', start_date=t.isoformat(), location='수원대학교 캔버스 이러닝')]))
    client.post('/internal/posts', json=body, headers=internal)
    b = {x['name']: x['alerts'] for x in client.get('/buildings').json()}
    assert [a['activity_title'] for a in b['미래혁신관']] == ['아카이브 갤러리'] and b['미래혁신관'][0]['kind'] == 'event'
    assert b['인문사회융합대학'] == []                      # 소식(alert_kind)이 아닌 일반 활동은 장소가 건물이어도 맵에 올리지 않는다
    assert b['지능형SW융합대학'] == []                      # 본문에 이름만 나온 건물에는 붙지 않는다
    assert client.get('/campus/alerts').json() == []        # 장소를 못 찾은 일반 활동은 맵에 올리지 않는다


def _mine_lines(client, auth):
    """달력(이번 달·다음 달)과 다가오는 일정에서 내가 담은 줄을 (일정 id, 시작일) 기준으로 중복 없이 모은다."""
    t = today_kst()
    later = t + timedelta(days=20)
    rows = []
    for y, m in {(t.year, t.month), (later.year, later.month)}:
        rows += client.get('/schedule/month', params={'year': y, 'month': m}, headers=auth).json()['events']
    rows += client.get('/schedule/upcoming', params={'limit': 20}, headers=auth).json()
    return {(e['id'], e['start_date']): e for e in rows if e['kind'] == 'mine'}


def test_활동을_담으면_세부_일정마다_일정이_생기고_건물이_붙는다(client, internal, auth):
    pid = _water_post(client, internal)
    aid = client.get(f'/posts/{pid}').json()['activities'][0]['id']
    r = client.post('/me/events', json={'activity_id': aid}, headers=auth)
    assert r.status_code == 201
    events = list(_mine_lines(client, auth).values())
    assert len(events) == 3 and {e['id'] for e in events} == {r.json()['id']}              # 하나를 담았는데 세 줄, 모두 같은 일정 id
    first = min(events, key=lambda e: e['start_date'])
    assert sorted(b['name'] for b in first['buildings']) == ['디자인앤아트대학', '제2공학관'] and first['alert_kind'] == 'water'
    assert first['start_time'] == '09:00'


def test_직접_담은_일정도_활동_일정도_전체_삭제한다(client, internal, auth):
    t = today_kst()
    eid = client.post('/me/events', json={'title': '개인 일정', 'start_date': t.isoformat()}, headers=auth).json()['id']
    assert client.delete(f'/me/events/{eid}', headers=auth).status_code == 204
    assert client.delete(f'/me/events/{eid}', headers=auth).status_code == 404


def test_정기_크롤링은_오래된_글을_저장하지_않는다():
    from datetime import datetime
    from suriefing.crawler.ai.heuristic import HeuristicAnalyzer
    from suriefing.crawler.base import PostSource, RawPost
    from suriefing.crawler.pipeline import run_post_source
    from suriefing.shared.schemas.ingest import PostKey
    from suriefing.shared.time_utils import KST

    class Src(PostSource):
        key = 'library'

        def list_posts(self):
            return [RawPost(external_id='new', title='새 글', url='u', posted_at=datetime.now(KST)),
                    RawPost(external_id='old', title='작년 글', url='u', posted_at=datetime.now(KST) - timedelta(days=400))]

        def fetch_body(self, post):
            return ''

    class Api:
        saved = []

        def filter_new(self, keys):
            return keys

        def upsert_post(self, p):
            self.saved.append(p.external_id)
            return type('R', (), {'created': True})()

    api = Api()
    run_post_source(Src.__new__(Src), api, HeuristicAnalyzer())
    assert api.saved == ['new']


# ── 수동 데이터(shared/manual_data.py) ─────────────────────────────


def test_수동_소식이_건물에_붙고_종료일이_없으면_계속_보인다(client, monkeypatch):
    from suriefing.api.services import building_service
    from suriefing.shared.manual_data import ManualAlert
    t = today_kst()
    monkeypatch.setattr(building_service, 'MANUAL_ALERTS', [
        ManualAlert('construction', '환경개선공사', ('사회관', '제1공학관'), t - timedelta(days=30)),
        ManualAlert('water', '끝난 단수', ('사회관',), t - timedelta(days=10), t - timedelta(days=5)),
        ManualAlert('event', '축제', (), t, t + timedelta(days=1))])
    b = {x['name']: x for x in client.get('/buildings').json()}
    assert [a['activity_title'] for a in b['사회관']['alerts']] == ['환경개선공사'] and b['사회관']['alerts'][0]['active'] is True
    assert b['사회관']['alerts'][0]['post_id'] is None and b['제1공학관']['alerts'][0]['end_date'] is None
    assert [a['activity_title'] for a in client.get('/campus/alerts').json()] == ['축제']


def test_학식_운영_변경은_기간_안에서만_적용된다(client, internal, monkeypatch):
    from suriefing.api.services import cafeteria
    from suriefing.shared.manual_data import CafeteriaOverride
    t = today_kst()
    for key, name in (('student', '학생식당'), ('staff', '교직원식당')):
        client.put('/internal/meals', headers=internal, json={'meals': [dict(
            cafeteria_key=key, cafeteria_name=name, date=t.isoformat(), meal_type='lunch', menu=['밥'], start_time='11:00', end_time='14:00')]})
    monkeypatch.setattr(cafeteria, 'CAFETERIA_OVERRIDES', [
        CafeteriaOverride('student', t, t, closed=True, note='운영 안 해요'),
        CafeteriaOverride('staff', t, t, meal_type='lunch', start_time='11:00', end_time='13:30', note='뷔페만')])
    cafes = {c['key']: c for c in client.get('/cafeteria').json()['cafeterias']}
    assert cafes['student']['meals'] == [] and cafes['student']['message'] == '운영 안 해요'
    assert cafes['staff']['meals'][0]['end_time'] == '13:30' and cafes['staff']['notice'] == '뷔페만'
    tomorrow = {c['key']: c for c in client.get('/cafeteria', params={'date': (t + timedelta(days=1)).isoformat()}).json()['cafeterias']}
    assert tomorrow['student']['notice'] is None and tomorrow['staff']['notice'] is None


# ── 팔로우한 건물 소식 알림 ───────────────────────────────────────


def test_팔로우한_건물의_정전_단수_공사만_알린다(client, internal, auth, monkeypatch):
    from suriefing.api.services import push_sender
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **p: sent.append(p) or 1)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})
    ids = {b['name']: b['id'] for b in client.get('/buildings').json()}
    notify = lambda: client.post('/internal/notify/new-posts', headers=internal)
    alerts = lambda: [p for p in sent if p['tag'].startswith('building-alerts')]   # 새 공지 알림(팔로우 건물 글)은 따로 간다
    t = today_kst()

    def post(ext, title, loc, kind, start, end=None):
        client.post('/internal/posts', json=dict(channel_key='notice_main', external_id=ext, title=title, url=f'https://x/{ext}',
            posted_at=f'{t.isoformat()}T09:00:00+09:00', analysis=dict(summary='s', model='t', importance='normal', activities=[
                dict(title=title, start_date=start.isoformat(), end_date=end.isoformat() if end else None, location=loc, alert_kind=kind)])), headers=internal)

    post('1', '제2공학관 단수', '제2공학관', 'water', t + timedelta(days=1))
    notify()
    assert alerts() == []                                                    # 팔로우하지 않았으면 알림 없음
    client.put(f"/buildings/{ids['제2공학관']}/follow", headers=auth)
    notify()
    assert len(alerts()) == 1 and alerts()[0]['title'] == '[단수] 제2공학관' and '제2공학관 단수' in alerts()[0]['body'] and alerts()[0]['url'].startswith('/notices/')
    notify()
    assert len(alerts()) == 1                                                # 같은 소식은 한 번만
    post('2', '제2공학관 행사', '제2공학관', 'event', t + timedelta(days=1))
    post('3', '먼 공사', '제2공학관', 'construction', t + timedelta(days=20))
    notify()
    assert len(alerts()) == 1                                                # 행사는 대상 종류가 아니고, 20일 뒤 소식은 아직 알리지 않는다
    client.put(f"/buildings/{ids['중앙도서관']}/follow", headers=auth)
    post('4', '도서관 정전', '중앙도서관', 'power', t)
    post('5', '제2공학관 공사', '제2공학관', 'construction', t + timedelta(days=2))
    post('6', '도서관 인터넷', '중앙도서관', 'network', t)
    notify()
    assert len(alerts()) == 2 and alerts()[1]['title'] == '내가 팔로우한 건물 소식 3건' and alerts()[1]['url'] == '/map'   # 여러 건이면 한 통으로


def test_팔로우한_건물의_소식을_담은_일정은_디데이_알림을_보내지_않는다(client, internal, auth, monkeypatch):
    from suriefing.api.services import push_sender
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **p: sent.append(p['title']) or 1)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})
    ids = {b['name']: b['id'] for b in client.get('/buildings').json()}
    t = today_kst()
    for ext, name in (('1', '제2공학관'), ('2', '중앙도서관')):
        client.post('/internal/posts', json=dict(channel_key='notice_main', external_id=ext, title=f'{name} 단수', url=f'https://x/{ext}',
            posted_at=f'{t.isoformat()}T09:00:00+09:00', analysis=dict(summary='s', model='t', importance='normal', activities=[
                dict(title=f'{name} 단수', start_date=(t + timedelta(days=1)).isoformat(), location=name, alert_kind='water')])), headers=internal)
    acts = [(a['id'], a['title']) for p in client.get('/posts').json()['items'] for a in client.get(f"/posts/{p['id']}").json()['activities']]
    for aid, _ in acts:
        client.post('/me/events', json={'activity_id': aid}, headers=auth)
    client.put(f"/buildings/{ids['제2공학관']}/follow", headers=auth)          # 제2공학관만 팔로우
    client.post('/internal/reminders/run', headers=internal)
    assert [s for s in sent if s.startswith('[D-1]')] == ['[D-1] 중앙도서관 단수']    # 팔로우한 건물 소식은 건너뛴다


def test_마감일만_있으면_end_date와_end_time만_쓴다(client, internal, auth):
    a = _analysis([_act(title='정규 퇴사', end_date=date(2026, 12, 22), end_time='17:00')])
    x = a.activities[0]
    assert (x.start_date, x.start_time, x.end_date, x.end_time) == (None, None, date(2026, 12, 22), '17:00')
    t = today_kst()
    body = dict(channel_key='dorm', external_id='21', title='퇴사', url='https://x/21', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(summary='s', model='t', activities=[dict(title='정규 퇴사', end_date=(t + timedelta(days=2)).isoformat(), end_time='17:00')]))
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    act = client.get(f'/posts/{pid}').json()['activities'][0]
    assert act['start_date'] is None and act['end_date'] == (t + timedelta(days=2)).isoformat() and act['end_time'] == '17:00'
    ev = client.post('/me/events', json={'activity_id': act['id']}, headers=auth).json()           # 마감일·마감 시각이 일정의 시작일·시작 시각이 된다
    assert ev['start_date'] == act['end_date'] and ev['end_date'] is None and ev['start_time'] == '17:00' and ev['end_time'] is None


def test_개방_소식은_open으로_건물에_붙는다(client, internal):
    t = today_kst()
    body = dict(channel_key='library', external_id='880', title='열람실 24시간 개방', url='https://x/880', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(summary='s', model='t', activities=[dict(title='열람실 24시간 개방', start_date=t.isoformat(), end_date=(t + timedelta(days=5)).isoformat(),
                                                                       location='중앙도서관 자유열람실', alert_kind='open')]))
    client.post('/internal/posts', json=body, headers=internal)
    lib = {b['name']: b for b in client.get('/buildings').json()}['중앙도서관']['alerts']
    assert [(a['kind'], a['activity_title']) for a in lib] == [('open', '열람실 24시간 개방')] and lib[0]['active'] is True
    a = _analysis([_act(title='개방', start_date=date(2026, 12, 2), alert_kind='open')]).activities[0]
    assert a.alert_kind == 'open'


# ── 공지 ↔ 건물 연결(관련 공지) ─────────────────────────────────


def _names(client, pid):
    return sorted(b['name'] for b in client.get(f'/posts/{pid}').json()['buildings'])


def test_본문에_단과대학_이름이_나열돼도_건물에_연결하지_않는다(client, internal):
    t = today_kst()
    def post(ext, title, content, activities=(), channel='notice_main'):
        body = dict(channel_key=channel, external_id=ext, title=title, url=f'https://x/{ext}', content=content, posted_at=f'{t.isoformat()}T09:00:00+09:00',
                    analysis=dict(summary='s', model='t', activities=list(activities)))
        return client.post('/internal/posts', json=body, headers=internal).json()['id']
    # 521: 전공배정 안내 — 본문에 대상 단과대학이 나열됨
    p521 = post('521', '2026-2학기 전공배정/변경 신청 안내', '자유전공 입학생: 인문사회융합대학, 경영공학대학 / 지능형SW융합대학 데이터과학부 / 음악테크놀로지대학')
    # 508: 퇴직 교원 명단 — 소속 단과대학이 표로 나옴
    p508 = post('508', '2027년 2월 퇴직교원 정부포상 추천대상자 공개 검증', '고영미 | 지능형SW융합대학 AI데이터과학부 | 교수 / 이성근 | 인문사회융합대학 | 교수')
    # 638: 뉴스레터 — 통계에 단과대학 이름, 장소는 미래혁신관
    p638 = post('638', '[EDISON] 12월호 뉴스레터', '자유전공학부 학생들은 인문사회융합대학(33.3%), 혁신공과대학(28%), 지능형SW융합대학(6.8%) 순으로 선택',
                [dict(title='아카이브 갤러리', start_date=t.isoformat(), location='미래혁신관 2층 로비', alert_kind='event')])
    assert _names(client, p521) == [] and _names(client, p508) == []
    assert _names(client, p638) == ['미래혁신관']                                       # 활동 장소만 연결
    # 제목에 건물이 나오면 연결, 세부 일정의 건물도 연결, 기숙사 채널은 기본 건물
    assert _names(client, post('1', '제2공학관 환경개선공사 안내', '본문')) == ['제2공학관']
    sess = dict(title='단수', alert_kind='water', sessions=[dict(start_date=t.isoformat(), buildings=['사회관', '제1공학관'])])
    assert _names(client, post('2', '단수 안내', '표에 건물이 나열됨', [sess])) == ['사회관', '제1공학관']
    assert _names(client, post('3', '퇴사 안내', '본문', channel='dorm')) == ['기숙사']


def test_장소가_없는_소식은_활동_제목의_건물에_붙는다(client, internal):
    t = today_kst()
    acts = [dict(title='기숙사 통금 해제', start_date=t.isoformat(), end_date=(t + timedelta(days=3)).isoformat(), alert_kind='open'),
            dict(title='도서관 자유열람실 24시간 개방', start_date=t.isoformat(), location='도서관 자유열람실', alert_kind='open')]
    body = dict(channel_key='dorm', external_id='925', title='기말고사 기숙사 통금 관련 안내', url='https://x/925', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(summary='s', model='t', activities=acts))
    client.post('/internal/posts', json=body, headers=internal)
    b = {x['name']: [a['activity_title'] for a in x['alerts']] for x in client.get('/buildings').json()}
    assert b['기숙사'] == ['기숙사 통금 해제'] and b['중앙도서관'] == ['도서관 자유열람실 24시간 개방']       # 통금 해제가 도서관에 붙지 않는다


def test_저장된_공지의_건물_연결을_다시_계산한다(client, internal):
    from suriefing.shared.database import SessionLocal
    from suriefing.shared.models import Building, Post
    body = dict(channel_key='notice_main', external_id='521', title='전공배정 안내', url='https://x/521', content='인문사회융합대학, 경영공학대학',
                posted_at=f'{today_kst().isoformat()}T09:00:00+09:00', analysis=dict(summary='s', model='t'))
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    with SessionLocal() as db:      # 예전 방식(본문 매칭)으로 연결돼 있던 상태를 만든다
        post = db.get(Post, pid)
        post.buildings = list(db.query(Building).filter(Building.name.in_(['인문사회융합대학', '경영공학대학'])))
        db.commit()
    assert _names(client, pid) == ['경영공학대학', '인문사회융합대학']
    dry = client.post('/internal/posts/relink-buildings', headers=internal).json()
    assert dry['applied'] is False and dry['count'] == 1 and dry['items'][0]['removed'] == ['경영공학대학', '인문사회융합대학']
    assert _names(client, pid) == ['경영공학대학', '인문사회융합대학']                    # 대상만 보여 줄 뿐 바꾸지 않는다
    assert client.post('/internal/posts/relink-buildings', params={'apply': True}, headers=internal).json()['count'] == 1
    assert _names(client, pid) == [] and client.post('/internal/posts/relink-buildings', headers=internal).json()['count'] == 0
