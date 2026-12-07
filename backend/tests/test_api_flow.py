from datetime import date, timedelta

from suriefing.api.services import push_sender
from suriefing.shared.models import PushSubscription
from suriefing.shared.time_utils import today_kst


def _post(i=1, **over):
    body = dict(channel_key='dorm', external_id=str(i), title=f'공지{i}', url=f'https://x/{i}', content='본문',
                posted_at=f'{today_kst().isoformat()}T09:00:00+09:00',
                analysis=dict(category='기숙사', importance='urgent', summary='요약', deadline=(today_kst() + timedelta(days=2)).isoformat(),
                              target=dict(), model='test'))
    body.update(over)
    return body


def test_internal_requires_key(client):
    assert client.post('/internal/posts', json=_post()).status_code == 401
    assert client.post('/internal/posts', json=_post(), headers={'X-API-Key': 'wrong'}).status_code == 401


def test_ingest_filter_and_list(client, internal):
    r = client.post('/internal/posts', json=_post(1), headers=internal)
    assert r.json()['created'] is True
    assert client.post('/internal/posts', json=_post(1, title='수정됨'), headers=internal).json()['created'] is False   # upsert
    new = client.post('/internal/posts/filter-new', headers=internal, json={'items': [
        {'channel_key': 'dorm', 'external_id': '1'}, {'channel_key': 'dorm', 'external_id': '2'}]}).json()['new']
    assert new == [{'channel_key': 'dorm', 'external_id': '2'}]
    posts = client.get('/posts').json()
    assert posts['total'] == 1 and posts['items'][0]['title'] == '수정됨' and posts['items'][0]['d_day'] == 2
    assert posts['items'][0]['is_new'] and posts['items'][0]['buildings'][0]['name'] == '기숙사'   # 채널 기본 건물 연결
    assert client.post('/internal/posts', json=_post(3, channel_key='nope'), headers=internal).status_code == 422


def test_personalized_ranking(client, internal, auth):
    # 3학년 대상 공지가 4학년 사용자에게는 뒤로 밀린다
    client.post('/internal/posts', json=_post(1, title='3학년 대상', analysis=dict(importance='required', target=dict(grades=[3]))), headers=internal)
    client.post('/internal/posts', json=_post(2, title='전체 대상', analysis=dict(importance='required', target=dict())), headers=internal)
    client.put('/users/me/profile', json={'grade': 4, 'major': '컴퓨터학부'}, headers=auth)
    items = client.get('/posts', headers=auth).json()['items']
    assert [p['title'] for p in items] == ['전체 대상', '3학년 대상'] and items[1]['matches_me'] is False
    client.put('/users/me/profile', json={'grade': 3, 'major': '컴퓨터학부'}, headers=auth)
    assert client.get('/posts', headers=auth).json()['items'][0]['title'] == '3학년 대상'


def test_my_events_and_schedule(client, internal, auth):
    pid = client.post('/internal/posts', json=_post(1), headers=internal).json()['id']
    assert client.post('/me/events', json={'post_id': pid}, headers=auth).status_code == 201
    assert client.post('/me/events', json={'post_id': pid}, headers=auth).status_code == 200   # 멱등
    assert client.get('/posts', headers=auth).json()['items'][0]['saved'] is True
    up = client.get('/schedule/upcoming', headers=auth).json()
    assert up[0]['kind'] == 'mine' and up[0]['d_day'] == 2
    no_deadline = client.post('/internal/posts', json=_post(2, analysis=dict(importance='normal')), headers=internal).json()['id']
    assert client.post('/me/events', json={'post_id': no_deadline}, headers=auth).status_code == 422   # 마감일 없는 공지는 날짜 필요
    ev = up[0]['id']
    assert client.delete(f'/me/events/{ev}', headers=auth).status_code == 204
    assert client.get('/schedule/upcoming', headers=auth).json() == []


def test_academic_and_cafeteria(client, internal):
    d = today_kst()
    client.put('/internal/academic-events', headers=internal, json={'events': [{'title': '기말고사', 'start_date': d.isoformat()}]})
    client.put('/internal/meals', headers=internal, json={'meals': [dict(
        cafeteria_key='student', cafeteria_name='학생식당', date=d.isoformat(), meal_type='lunch', menu=['밥', '국'], price=5500)]})
    home = client.get('/home').json()
    assert home['upcoming_events'][0]['title'] == '기말고사' and home['nickname'] is None
    assert home['today_meals'][0]['meals'][0]['menu'] == ['밥', '국']
    week = client.get('/cafeteria/week').json()
    assert len(week['days']) == 7


def test_buildings_follow_and_push(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **kw: sent.append(kw) or True)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})

    client.post('/internal/posts', json=_post(1, analysis=dict(importance='normal', target=dict())), headers=internal)
    assert sent == []                                              # 일반 공지 + 팔로우 없음 → 알림 없음
    bid = next(b['id'] for b in client.get('/buildings').json() if b['name'] == '기숙사')
    assert client.put(f'/buildings/{bid}/follow', headers=auth).status_code == 204
    client.post('/internal/posts', json=_post(2, analysis=dict(importance='normal', target=dict())), headers=internal)
    assert len(sent) == 1                                          # 팔로우한 건물의 공지 → 알림
    client.post('/internal/posts', json=_post(2, analysis=dict(importance='normal', target=dict())), headers=internal)
    assert len(sent) == 1                                          # 같은 글 재수집 → 중복 알림 없음
    client.post('/internal/posts', json=_post(3, analysis=dict(importance='urgent', target=dict(grades=[2]))), headers=internal)
    client.put('/users/me/profile', json={'grade': 4}, headers=auth)
    client.post('/internal/posts', json=_post(4, analysis=dict(importance='urgent', target=dict(grades=[2]))), headers=internal)
    assert len(sent) == 2                                          # 긴급이어도 대상(2학년)이 아니면 알림 없음 (3번은 프로필 설정 전이라 발송됨)
    client.patch('/users/me/settings', json={'notify_enabled': False}, headers=auth)
    client.post('/internal/posts', json=_post(5, analysis=dict(importance='urgent', target=dict())), headers=internal)
    assert len(sent) == 2                                          # 알림 끄면 발송 안 함
    assert client.get('/buildings?following=true', headers=auth).json()[0]['followed'] is True


def test_old_posts_do_not_push(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **kw: sent.append(kw) or True)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})
    old = (today_kst() - timedelta(days=30)).isoformat()
    client.post('/internal/posts', json=_post(1, posted_at=f'{old}T09:00:00+09:00'), headers=internal)
    assert sent == []   # 최초 대량 수집 시 알림 폭탄 방지


def test_profile_and_withdraw(client, auth):
    me = client.get('/users/me', headers=auth).json()
    assert me['profile_completed'] is False and me['nickname'] == '테스터'
    me = client.put('/users/me/profile', json={'affiliation': 'grad', 'major': 'AI', 'grade': 2}, headers=auth).json()
    assert me['profile']['grade'] is None and me['profile_completed'] is True    # 대학원생은 학년 없음
    assert client.put('/users/me/profile', json={'grade': 9}, headers=auth).status_code == 422
    assert client.delete('/users/me', headers=auth).status_code == 204
    assert client.get('/users/me', headers=auth).status_code == 401


def test_reminders(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **kw: sent.append(kw) or True)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})
    client.post('/me/events', headers=auth, json={'title': '내 일정', 'start_date': (today_kst() + timedelta(days=1)).isoformat()})
    client.post('/internal/reminders/run', headers=internal)
    assert len(sent) == 1 and sent[0]['title'].startswith('D-1')
    client.post('/internal/reminders/run', headers=internal)
    assert len(sent) == 1   # 같은 날 재실행해도 중복 없음


def test_kakao_callback_flow(client, monkeypatch):
    from suriefing.api.security import create_token, decode_token
    from suriefing.api.services import kakao
    monkeypatch.setattr(kakao, 'fetch_kakao_user', lambda code: {'id': 123, 'kakao_account': {'profile': {'nickname': '카카오유저'}}})
    state = create_token('s', minutes=5, type='state')
    r = client.get('/auth/kakao/callback', params={'code': 'abc', 'state': state}, follow_redirects=False)
    assert r.status_code in (302, 307) and '/auth/callback#token=' in r.headers['location']
    token = r.headers['location'].split('#token=')[1]
    assert decode_token(token)['type'] == 'access'
    me = client.get('/users/me', headers={'Authorization': f'Bearer {token}'}).json()
    assert me['nickname'] == '카카오유저'
    # 잘못된 state / 로그인 취소는 에러와 함께 프론트로 돌려보낸다
    bad = client.get('/auth/kakao/callback', params={'code': 'abc', 'state': 'x'}, follow_redirects=False)
    assert 'error=invalid_state' in bad.headers['location']
    assert 'error=access_denied' in client.get('/auth/kakao/callback', params={'error': 'access_denied'}, follow_redirects=False).headers['location']
    # access 토큰을 state 자리에 넣어도 거부
    assert 'invalid_state' in client.get('/auth/kakao/callback', params={'code': 'a', 'state': token}, follow_redirects=False).headers['location']


def test_dev_login_disabled_by_default(client, monkeypatch):
    from suriefing.shared.config import settings
    monkeypatch.setattr(settings, 'dev_login_enabled', False)
    assert client.post('/auth/dev-login').status_code == 404


def test_read_state(client, internal, auth):
    """읽음: 로그인 사용자만 기록·조회, 여러 번 불러도 안전, 사용자별로 따로."""
    a = client.post('/internal/posts', json=_post(1), headers=internal).json()['id']
    b = client.post('/internal/posts', json=_post(2), headers=internal).json()['id']
    # 비로그인: is_read 는 null, 읽음 처리는 401
    assert client.get('/posts').json()['items'][0]['is_read'] is None
    assert client.put(f'/posts/{a}/read').status_code == 401
    assert client.get('/posts', headers=auth).json()['items'][0]['is_read'] is False
    # 읽음 처리 (멱등) → 목록·상세에 반영
    assert client.put(f'/posts/{a}/read', headers=auth).status_code == 204
    assert client.put(f'/posts/{a}/read', headers=auth).status_code == 204
    by_id = {p['id']: p for p in client.get('/posts', headers=auth).json()['items']}
    assert by_id[a]['is_read'] is True and by_id[b]['is_read'] is False
    assert client.get(f'/posts/{a}', headers=auth).json()['is_read'] is True
    assert client.put('/posts/9999/read', headers=auth).status_code == 404
    # 다른 사용자에게는 영향 없음
    other = client.post('/auth/dev-login', params={'nickname': '다른사람'}).json()['access_token']
    other_auth = {'Authorization': f'Bearer {other}'}
    assert all(p['is_read'] is False for p in client.get('/posts', headers=other_auth).json()['items'])


def test_saved_event_id(client, internal, auth):
    """담은 공지는 일정 id 를 같이 줘서, 취소할 때 일정 id 를 따로 찾지 않아도 된다."""
    pid = client.post('/internal/posts', json=_post(1), headers=internal).json()['id']
    assert client.get('/posts', headers=auth).json()['items'][0]['saved_event_id'] is None
    ev = client.post('/me/events', json={'post_id': pid}, headers=auth).json()['id']
    item = client.get('/posts', headers=auth).json()['items'][0]
    assert item['saved'] is True and item['saved_event_id'] == ev
    assert client.get(f'/posts/{pid}', headers=auth).json()['saved_event_id'] == ev
    assert client.get('/posts').json()['items'][0]['saved_event_id'] is None   # 비로그인
    client.delete(f'/me/events/{ev}', headers=auth)
    assert client.get('/posts', headers=auth).json()['items'][0]['saved_event_id'] is None
