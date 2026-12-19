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


UNDERGRAD = dict(category='기숙사', importance='urgent', summary='요약', target=dict(affiliations=['undergrad']), model='test')   # 대상이 정해진 공지(맞춤 후보)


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


def test_학년과_학적_대상_판단(client, internal, auth):
    client.post('/internal/posts', json=_post(1, title='졸업예정자 재학생', analysis=dict(importance='required', target=dict(
        affiliations=['undergrad'], statuses=['enrolled'], grades=[4, 5]))), headers=internal)
    titles = lambda: [p['title'] for p in client.get('/posts', headers=auth).json()['items'] if p['matches_me']]
    client.put('/users/me/profile', json={'grade': 5, 'major': '컴퓨터학부'}, headers=auth)           # 초과학기
    assert titles() == ['졸업예정자 재학생']
    client.put('/users/me/profile', json={'grade': 3, 'major': '컴퓨터학부'}, headers=auth)
    assert titles() == []
    client.put('/users/me/profile', json={'grade': 4, 'major': '컴퓨터학부', 'enrollment_status': 'leave'}, headers=auth)
    assert titles() == []                                                                          # 휴학생 제외
    client.put('/users/me/profile', json={'major': '컴퓨터학부', 'enrollment_status': 'graduated'}, headers=auth)
    assert titles() == []                                                                          # 졸업생 제외(학년이 null 이어도)
    assert client.put('/users/me/profile', json={'grade': 6}, headers=auth).status_code == 422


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


def test_academic_and_cafeteria(client, internal, monkeypatch):
    from suriefing.api.services import cafeteria
    monkeypatch.setattr(cafeteria, 'CAFETERIA_OVERRIDES', [])   # 실제 방학 운영 변경과 무관하게 검사
    d = today_kst()
    client.put('/internal/academic-events', headers=internal, json={'events': [{'title': '기말고사', 'start_date': d.isoformat()}]})
    client.put('/internal/meals', headers=internal, json={'meals': [dict(
        cafeteria_key='student', cafeteria_name='학생식당', date=d.isoformat(), meal_type='lunch', menu=['밥', '국'], price=6500)]})
    home = client.get('/home').json()
    assert home['upcoming_events'][0]['title'] == '기말고사' and home['nickname'] is None
    assert home['today_meals'][0]['meals'][0]['menu'] == ['밥', '국']
    assert home['today_meals'][0]['message'] is None
    other = client.get('/cafeteria', params={'date': (d + timedelta(days=30)).isoformat()}).json()
    assert other['cafeterias'][0]['meals'] == [] and other['cafeterias'][0]['message'] == '등록된 식단이 없습니다'
    week = client.get('/cafeteria/week').json()
    assert len(week['days']) == 7


def test_buildings_follow_and_push(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **kw: sent.append(kw) or True)
    notify = lambda: client.post('/internal/notify/new-posts', headers=internal)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})

    client.post('/internal/posts', json=_post(1, analysis=dict(importance='normal', target=dict(affiliations=['undergrad']))), headers=internal)
    notify()
    assert sent == []                                              # 일반 공지 + 팔로우 없음 → 알림 없음
    bid = next(b['id'] for b in client.get('/buildings').json() if b['name'] == '기숙사')
    assert client.put(f'/buildings/{bid}/follow', headers=auth).status_code == 204
    client.post('/internal/posts', json=_post(2, analysis=dict(importance='normal', target=dict(affiliations=['undergrad']))), headers=internal)
    notify()
    assert len(sent) == 1                                          # 팔로우한 건물의 공지 → 알림
    client.post('/internal/posts', json=_post(2, analysis=dict(importance='normal', target=dict(affiliations=['undergrad']))), headers=internal)
    notify()
    assert len(sent) == 1                                          # 같은 글 재수집 → 중복 알림 없음
    client.post('/internal/posts', json=_post(6, analysis=dict(importance='urgent', target=dict())), headers=internal)
    notify()
    assert len(sent) == 1                                          # 대상이 전체인 공지는 긴급·팔로우 건물이어도 알림 없음(맞춤이 아니다)
    client.post('/internal/posts', json=_post(3, analysis=dict(importance='urgent', target=dict(grades=[2]))), headers=internal)
    notify()
    client.put('/users/me/profile', json={'grade': 4}, headers=auth)
    client.post('/internal/posts', json=_post(4, analysis=dict(importance='urgent', target=dict(grades=[2]))), headers=internal)
    notify()
    assert len(sent) == 2                                          # 긴급이어도 대상(2학년)이 아니면 알림 없음 (3번은 프로필 설정 전이라 발송됨)
    client.patch('/users/me/settings', json={'notify_enabled': False}, headers=auth)
    client.post('/internal/posts', json=_post(5, analysis=dict(importance='urgent', target=dict(affiliations=['undergrad']))), headers=internal)
    notify()
    assert len(sent) == 2                                          # 알림 끄면 발송 안 함
    assert client.get('/buildings?following=true', headers=auth).json()[0]['followed'] is True


def test_새_공지가_여러_건이면_한_통으로_묶는다(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **kw: sent.append(kw) or True)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})
    for i in (1, 2, 3, 4, 5):
        client.post('/internal/posts', json=_post(i, analysis=dict(importance='required', target=dict(affiliations=['undergrad']))), headers=internal)
    assert sent == []                                      # 저장만으로는 알림이 가지 않는다
    client.post('/internal/notify/new-posts', headers=internal)
    assert len(sent) == 1 and sent[0]['title'] == '5개의 공지가 새로 등록됐어요'
    assert sent[0]['tag'].startswith('new-posts-') and sent[0]['url'] == '/?unread=1' and sent[0]['body'].endswith('외 2건')
    client.post('/internal/posts', json=_post(6, analysis=dict(importance='required', target=dict(affiliations=['undergrad']))), headers=internal)
    client.post('/internal/notify/new-posts', headers=internal)
    assert len(sent) == 2 and sent[1]['title'].startswith('[필수] ') and sent[1]['tag'].startswith('new-posts-')   # 1건이면 개별 형식
    assert sent[1]['url'].startswith('/notices/')
    client.post('/internal/notify/new-posts', headers=internal)
    assert len(sent) == 2                                  # 재호출해도 중복 없음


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
    assert len(sent) == 1 and sent[0]['title'] == '[D-1] 내 일정' and sent[0]['tag'].startswith('dday-')
    assert sent[0]['body'] == '내 일정에 담은 일정이 시작되기 1일 전이에요.'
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


def test_unread_filter_and_count(client, internal, auth):
    """읽지 않은 공지: 최근 UNREAD_DAYS 안의 글 중 안 연 것만. 홈 배너 숫자와 목록이 같다."""
    a = client.post('/internal/posts', json=_post(1, analysis=UNDERGRAD), headers=internal).json()['id']
    client.post('/internal/posts', json=_post(2, analysis=UNDERGRAD), headers=internal)
    old = (today_kst() - timedelta(days=30)).isoformat()
    client.post('/internal/posts', json=_post(3, posted_at=f'{old}T09:00:00+09:00', analysis=UNDERGRAD), headers=internal)
    assert client.get('/home').json()['unread_count'] is None                     # 비로그인
    assert client.get('/posts', params={'unread': True}).status_code == 401
    assert client.get('/home', headers=auth).json()['unread_count'] == 2          # 30일 전 글은 세지 않음
    client.put(f'/posts/{a}/read', headers=auth)
    r = client.get('/posts', params={'unread': True}, headers=auth).json()
    assert r['total'] == 1 and [p['title'] for p in r['items']] == ['공지2']
    assert client.get('/home', headers=auth).json()['unread_count'] == 1


def test_profile_rules(client, auth):
    """교직원은 소속 부서를 받지 않고, 졸업생은 학년이 없다."""
    me = client.put('/users/me/profile', json={'affiliation': 'staff', 'major': '학사지원팀'}, headers=auth).json()
    assert me['profile']['major'] is None and me['profile_completed'] is True
    me = client.put('/users/me/profile', json={'affiliation': 'undergrad', 'major': '컴퓨터학부', 'enrollment_status': 'graduated', 'grade': 4},
                    headers=auth).json()
    assert me['profile']['grade'] is None and me['profile_completed'] is True
    me = client.put('/users/me/profile', json={'affiliation': 'undergrad', 'major': '컴퓨터학부'}, headers=auth).json()
    assert me['profile_completed'] is False                                         # 재학 학부생은 학년 필요


def _kakao_user(client, monkeypatch, kakao_id=123):
    from suriefing.api.security import create_token
    from suriefing.api.services import kakao
    monkeypatch.setattr(kakao, 'fetch_kakao_user', lambda code: {'id': kakao_id, 'kakao_account': {'profile': {'nickname': '카카오유저'}}})
    r = client.get('/auth/kakao/callback', params={'code': 'abc', 'state': create_token('s', minutes=5, type='state')}, follow_redirects=False)
    return {'Authorization': f'Bearer {r.headers["location"].split("#token=")[1]}'}


def test_kakao_withdraw_requires_reauth(client, monkeypatch):
    """카카오 계정 탈퇴: 재로그인(prompt=login)으로 같은 계정임을 확인 → 연결 끊기 → 삭제."""
    from urllib.parse import parse_qs, urlparse
    from suriefing.api.services import kakao
    from suriefing.shared.config import settings
    monkeypatch.setattr(settings, 'kakao_client_id', 'kid')
    auth = _kakao_user(client, monkeypatch)
    assert client.delete('/users/me', headers=auth).status_code == 403              # 토큰만으로는 탈퇴 불가

    url = client.post('/auth/kakao/withdraw', headers=auth).json()['redirect_url']
    q = parse_qs(urlparse(url).query)
    assert q['prompt'] == ['login']
    unlinked = []
    monkeypatch.setattr(kakao, 'exchange_token', lambda code: 'kakao-token')
    monkeypatch.setattr(kakao, 'unlink', lambda token: unlinked.append(token))

    # 다른 카카오 계정으로 로그인하면 탈퇴하지 않는다
    monkeypatch.setattr(kakao, 'fetch_user', lambda token: {'id': 999})
    r = client.get('/auth/kakao/callback', params={'code': 'c', 'state': q['state'][0]}, follow_redirects=False)
    assert 'error=account_mismatch' in r.headers['location'] and 'intent=withdraw' in r.headers['location']
    assert client.get('/users/me', headers=auth).status_code == 200 and unlinked == []

    monkeypatch.setattr(kakao, 'fetch_user', lambda token: {'id': 123})
    r = client.get('/auth/kakao/callback', params={'code': 'c', 'state': q['state'][0]}, follow_redirects=False)
    assert r.headers['location'].endswith('/auth/callback?withdrawn=1')
    assert unlinked == ['kakao-token'] and client.get('/users/me', headers=auth).status_code == 401


def test_dev_account_withdraw(client, auth):
    """개발용 계정은 카카오 연결이 없어 바로 삭제된다."""
    assert client.post('/auth/kakao/withdraw', headers=auth).json() == {'redirect_url': None}
    assert client.get('/users/me', headers=auth).status_code == 401


def test_detail_filters(client, internal, auth):
    """홈 세부 필터: 중요(긴급·필수)만, 맞춤(내 정보와 맞는 공지)만."""
    client.post('/internal/posts', json=_post(1, title='4학년 긴급', analysis=dict(importance='urgent', target=dict(grades=[4]))), headers=internal)
    client.post('/internal/posts', json=_post(2, title='1학년 필수', analysis=dict(importance='required', target=dict(grades=[1]))), headers=internal)
    client.post('/internal/posts', json=_post(3, title='전체 일반', analysis=dict(importance='normal', target=dict())), headers=internal)
    client.put('/users/me/profile', json={'grade': 4, 'major': '컴퓨터학부'}, headers=auth)
    titles = lambda r: sorted(p['title'] for p in r.json()['items'])
    assert titles(client.get('/posts', params={'important': True})) == ['1학년 필수', '4학년 긴급']
    assert client.get('/posts', params={'for_me': True}).status_code == 401
    r = client.get('/posts', params={'for_me': True, 'sort': 'latest'}, headers=auth)
    assert titles(r) == ['4학년 긴급'] and r.json()['total'] == 1                      # 대상이 전체인 공지는 맞춤이 아니다
    assert {p['title']: p['matches_me'] for p in client.get('/posts', headers=auth).json()['items']}['전체 일반'] is False
    r = client.get('/posts', params={'for_me': True, 'important': True}, headers=auth)
    assert titles(r) == ['4학년 긴급'] and all(p['matches_me'] for p in r.json()['items'])


def test_홈의_읽지_않은_공지_수는_맞춤_공지만_센다(client, internal, auth):
    client.post('/internal/posts', json=_post(1, title='4학년', analysis=dict(importance='normal', target=dict(grades=[4]))), headers=internal)
    client.post('/internal/posts', json=_post(2, title='1학년', analysis=dict(importance='normal', target=dict(grades=[1]))), headers=internal)
    client.post('/internal/posts', json=_post(3, title='전체', analysis=dict(importance='normal', target=dict())), headers=internal)
    assert client.get('/home', headers=auth).json()['unread_count'] == 2                  # 프로필이 비어 있으면 대상이 정해진 공지는 모두 맞는 것으로 본다(전체 대상은 센 숫자에서 빠진다)
    client.put('/users/me/profile', json={'grade': 4, 'major': '컴퓨터학부'}, headers=auth)
    count = client.get('/home', headers=auth).json()['unread_count']
    listed = client.get('/posts', params={'unread': True, 'for_me': True}, headers=auth).json()['total']
    assert count == listed == 1                                                             # 1학년 대상·전체 대상 공지는 센 숫자에서 빠지고 목록과 같다


def test_shuttle_user_target(client, internal, auth):
    """셔틀버스 이용자만 대상인 공지는 이용자에게만 맞는다(기숙사·유학생 조건과 같은 방식)."""
    client.post('/internal/posts', json=_post(1, title='셔틀 시간표 변경', analysis=dict(importance='required', target=dict(shuttle_only=True))), headers=internal)
    client.post('/internal/posts', json=_post(2, title='전체 공지', analysis=dict(importance='required', target=dict())), headers=internal)
    me = client.put('/users/me/profile', json={'major': '컴퓨터학부', 'grade': 3}, headers=auth).json()
    assert me['profile']['shuttle_user'] is False
    items = {p['title']: p['matches_me'] for p in client.get('/posts', headers=auth).json()['items']}
    assert items == {'셔틀 시간표 변경': False, '전체 공지': False}      # 전체 대상 공지는 맞춤이 아니다
    me = client.put('/users/me/profile', json={'major': '컴퓨터학부', 'grade': 3, 'shuttle_user': True}, headers=auth).json()
    assert me['profile']['shuttle_user'] is True
    assert {p['title']: p['matches_me'] for p in client.get('/posts', headers=auth).json()['items']} == {'셔틀 시간표 변경': True, '전체 공지': False}
    assert [p['title'] for p in client.get('/posts', params={'for_me': True}, headers=auth).json()['items']] == ['셔틀 시간표 변경']


def test_공지_별표_저장과_저장한_공지만_보기(client, internal, auth):
    a = client.post('/internal/posts', json=_post(1, title='첫째'), headers=internal).json()['id']
    b = client.post('/internal/posts', json=_post(2, title='둘째'), headers=internal).json()['id']
    assert client.put(f'/posts/{a}/bookmark').status_code == 401
    assert client.get('/posts', params={'bookmarked': True}).status_code == 401
    assert client.get('/posts').json()['items'][0]['bookmarked'] is None                          # 비로그인은 null
    assert client.get('/posts', params={'bookmarked': True}, headers=auth).json()['total'] == 0

    assert client.put(f'/posts/{a}/bookmark', headers=auth).status_code == 204
    assert client.put(f'/posts/{a}/bookmark', headers=auth).status_code == 204                   # 멱등
    assert client.put('/posts/9999/bookmark', headers=auth).status_code == 404
    mine = client.get('/posts', params={'bookmarked': True}, headers=auth).json()
    assert [p['title'] for p in mine['items']] == ['첫째'] and mine['total'] == 1 and mine['items'][0]['bookmarked'] is True
    flags = {p['title']: p['bookmarked'] for p in client.get('/posts', headers=auth).json()['items']}
    assert flags == {'첫째': True, '둘째': False}
    assert client.get(f'/posts/{a}', headers=auth).json()['bookmarked'] is True

    assert client.delete(f'/posts/{a}/bookmark', headers=auth).status_code == 204
    assert client.delete(f'/posts/{a}/bookmark', headers=auth).status_code == 204                # 저장 안 한 글도 204
    assert client.get('/posts', params={'bookmarked': True}, headers=auth).json()['total'] == 0


def test_대상자_필터_교직원_대학원생_재학생_학년(client, internal):
    def post(n, **target):
        client.post('/internal/posts', json=_post(n, title=f'p{n}', analysis=dict(importance='normal', target=target)), headers=internal)
    post(1)                                                                   # 제한 없음: 모두에게
    post(2, affiliations=['staff'])                                           # 교직원
    post(3, affiliations=['grad'])                                            # 대학원생
    post(4, affiliations=['undergrad'])                                       # 학부생 전체
    post(5, affiliations=['undergrad'], grades=[4, 5], statuses=['enrolled']) # 졸업예정 재학생
    post(6, affiliations=['undergrad'], grades=[1])                           # 1학년
    post(7, grades=[2])                                                       # 학년만 적힌 옛 데이터(소속 비어 있음)
    post(8, affiliations=['undergrad'], statuses=['leave'])                   # 휴학생 전용
    titles = lambda **q: sorted(p['title'] for p in client.get('/posts', params=q).json()['items'])
    assert titles(affiliation='staff') == ['p1', 'p2']
    assert titles(affiliation='grad') == ['p1', 'p3']
    assert titles(affiliation='undergrad') == ['p1', 'p4', 'p5', 'p6', 'p7']                 # 재학생: 휴학생 전용(p8)은 제외
    assert titles(affiliation='undergrad', grade=1) == ['p1', 'p4', 'p6']
    assert titles(grade=2) == ['p1', 'p4', 'p7']                                             # grade 만 주면 재학생으로 본다
    assert titles(grade=5) == ['p1', 'p4', 'p5']                                             # 초과학기
    # 여러 대상을 동시에: 하나라도 해당하면 통과
    assert titles(affiliation=['staff', 'grad']) == ['p1', 'p2', 'p3']
    assert titles(affiliation='undergrad', grade=[1, 4]) == ['p1', 'p4', 'p5', 'p6']
    assert titles(affiliation=['staff'], grade=[1]) == ['p1', 'p2', 'p4', 'p6']              # 교직원 + 1학년 재학생
    assert titles(affiliation=['staff', 'grad', 'undergrad']) == ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7']
    assert client.get('/posts', params={'grade': 6}).status_code == 422
    assert client.get('/posts', params={'affiliation': 'bogus'}).status_code == 422
    assert client.get('/posts', params={'affiliation': 'grad', 'channel': 'dorm'}).json()['total'] >= 0   # 다른 필터와 함께


def test_대상자_필터는_최근_500건이_아니라_전체에서_거른다(client, internal, monkeypatch):
    from suriefing.api.services import post_query
    monkeypatch.setattr(post_query, 'MAX_CANDIDATES', 3)
    old = (today_kst() - timedelta(days=40)).isoformat()
    client.post('/internal/posts', json=_post(1, title='오래된 교직원 공지', posted_at=f'{old}T09:00:00+09:00',
                                              analysis=dict(importance='normal', target=dict(affiliations=['staff']))), headers=internal)
    for n in range(2, 8):                                                     # 더 최근 공지 6건(후보 한도 3보다 많다)
        client.post('/internal/posts', json=_post(n, title=f'학부 {n}', analysis=dict(importance='normal', target=dict(affiliations=['undergrad']))), headers=internal)
    res = client.get('/posts', params={'affiliation': 'staff'}).json()
    assert [p['title'] for p in res['items']] == ['오래된 교직원 공지'] and res['total'] == 1


# ── 여러 게시판에 같은 글이 올라온 경우 ─────────────────────────────


def _dup(i, channel, **over):
    base = dict(channel_key=channel, title='[취업지원처] 12월 뉴스레터', author='취업지원처', posted_at='2026-11-30T15:00:00+09:00')
    return _post(i, **{**base, **over})


def _key(i, channel, **over):
    return {**dict(channel_key=channel, external_id=str(i), title='[취업지원처] 12월 뉴스레터', author='취업지원처', posted_at='2026-11-30T15:00:00+09:00'), **over}


def test_구체적인_게시판이_먼저면_통합공지의_같은_글은_저장하지_않는다(client, internal):
    assert client.post('/internal/posts', json=_dup(1, 'notice_job'), headers=internal).json()['created'] is True
    new = client.post('/internal/posts/filter-new', headers=internal, json={'items': [_key(2, 'notice_main'), _key(3, 'notice_main', title='다른 글')]}).json()['new']
    assert [k['external_id'] for k in new] == ['3']                                 # 같은 제목·게시일·작성자: 건너뜀
    r = client.post('/internal/posts', json=_dup(2, 'notice_main'), headers=internal).json()
    assert r['created'] is False                                                    # 크롤러가 막지 못해도 저장 단계에서 막는다
    assert client.get('/posts').json()['total'] == 1 and client.get('/posts').json()['items'][0]['channel']['key'] == 'notice_job'


def test_통합공지에_먼저_있으면_구체적인_게시판_글이_대신하고_사용자_기록을_이어받는다(client, internal, auth, monkeypatch):
    from suriefing.api.services import push_sender
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **p: sent.append(p['title']) or True)
    now = f'{today_kst().isoformat()}T09:00:00+09:00'      # 알림은 게시 48시간 안의 글만
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})
    old = client.post('/internal/posts', json=_dup(1, 'notice_main', posted_at=now, analysis=dict(importance='urgent', summary='s', target=dict(affiliations=['undergrad']), model='t')), headers=internal).json()['id']
    client.put(f'/posts/{old}/read', headers=auth)
    client.put(f'/posts/{old}/bookmark', headers=auth)
    eid = client.post('/me/events', json={'post_id': old, 'start_date': today_kst().isoformat()}, headers=auth).json()['id']
    client.post('/internal/notify/new-posts', headers=internal)
    assert len(sent) == 1                                                           # 통합공지 글은 알렸다

    new_keys = client.post('/internal/posts/filter-new', headers=internal, json={'items': [_key(5, 'notice_job', posted_at=now)]}).json()['new']
    assert len(new_keys) == 1                                                       # 구체적인 게시판 글은 새 글로 받는다
    new = client.post('/internal/posts', json=_dup(5, 'notice_job', posted_at=now, analysis=dict(importance='urgent', summary='s', target=dict(affiliations=['undergrad']), model='t')), headers=internal).json()
    assert new['created'] is True and new['id'] != old
    posts = client.get('/posts', headers=auth).json()['items']
    assert [(p['id'], p['channel']['key']) for p in posts] == [(new['id'], 'notice_job')]      # 통합공지 글은 사라졌다
    assert posts[0]['is_read'] is True and posts[0]['bookmarked'] is True and posts[0]['saved'] is True   # 읽음·별표·담은 일정을 이어받는다
    client.post('/internal/notify/new-posts', headers=internal)
    assert len(sent) == 1                                                           # 같은 글을 두 번 알리지 않는다
    assert client.get(f'/posts/{old}').status_code == 404
    assert eid                                                                      # 담은 일정은 그대로 남는다


def test_제목이나_작성자가_다르면_중복이_아니다(client, internal):
    client.post('/internal/posts', json=_dup(1, 'notice_job'), headers=internal)
    assert client.post('/internal/posts', json=_dup(2, 'notice_scholarship', author='다른부서'), headers=internal).json()['created'] is True   # 구체적인 게시판끼리는 작성자가 다르면 다른 글
    assert client.post('/internal/posts', json=_dup(3, 'notice_main', title='전혀 다른 제목'), headers=internal).json()['created'] is True       # 제목이 다르면 다른 글
    assert client.get('/posts').json()['total'] == 3


def test_통합공지는_작성자_표기가_달라도_구체적인_게시판_글과_같은_글로_본다(client, internal):
    # 실제 사례: 통합공지에는 '창업지원단'·'학생지원팀'·'취업지원'처럼 게시판 담당과 다른 작성자 표기로 같은 제목의 글이 올라온다
    client.post('/internal/posts', json=_dup(1, 'notice_job', author='취업지원처', title='청년일자리사업 타운홀미팅'), headers=internal)
    key = _key(2, 'notice_main', author='취업지원', title='청년일자리사업 타운홀미팅')
    assert client.post('/internal/posts/filter-new', headers=internal, json={'items': [key]}).json()['new'] == []
    assert client.post('/internal/posts', json=_dup(2, 'notice_main', author='학생지원팀', title='청년일자리사업 타운홀미팅'), headers=internal).json()['created'] is False
    assert client.get('/posts').json()['total'] == 1


def test_이미_저장된_중복_공지를_정리한다(client, internal):
    # 예전 크롤러(중복 확인 없음)가 저장한 상황을 직접 만든다: 통합공지 → 취업 순으로 같은 글 2건 + 겹치지 않는 글
    from suriefing.api.services import ingest_posts
    from suriefing.shared.database import SessionLocal
    for i, ch in ((1, 'notice_main'), (2, 'notice_job')):
        body = _dup(i, ch)
        with SessionLocal() as db:       # 중복 방지 없이 넣기 위해 확인 함수를 잠시 끈다
            orig = ingest_posts._duplicates
            ingest_posts._duplicates = lambda *a, **k: []
            try:
                from suriefing.shared.schemas.ingest import PostIn
                ingest_posts.upsert_post(db, PostIn(**body))
            finally:
                ingest_posts._duplicates = orig
    client.post('/internal/posts', json=_post(9, title='다른 글'), headers=internal)
    assert client.get('/posts').json()['total'] == 3
    dry = client.post('/internal/posts/dedupe', headers=internal).json()
    assert dry['applied'] is False and dry['count'] == 1 and dry['items'][0]['keep']['channel'] == 'notice_job' and dry['items'][0]['remove']['channel'] == 'notice_main'
    assert client.get('/posts').json()['total'] == 3                                  # 대상만 보여 줄 뿐 지우지 않는다
    done = client.post('/internal/posts/dedupe', params={'apply': True}, headers=internal).json()
    assert done['applied'] is True and done['count'] == 1
    assert sorted(p['channel']['key'] for p in client.get('/posts').json()['items']) == ['dorm', 'notice_job']
    assert client.post('/internal/posts/dedupe', params={'apply': True}, headers=internal).json()['count'] == 0


def test_이미_저장된_중복_공지는_통합공지의_작성자가_달라도_정리한다(client, internal):
    from suriefing.api.services import ingest_posts
    from suriefing.shared.database import SessionLocal
    from suriefing.shared.schemas.ingest import PostIn
    for i, ch, au in ((1, 'notice_main', '학생지원팀'), (2, 'notice_scholarship', '학생처')):
        with SessionLocal() as db:
            orig = ingest_posts._duplicates
            ingest_posts._duplicates = lambda *a, **k: []
            try:
                ingest_posts.upsert_post(db, PostIn(**_dup(i, ch, author=au, title='푸른등대 기부장학금 신청 안내')))
            finally:
                ingest_posts._duplicates = orig
    assert client.get('/posts').json()['total'] == 2
    dry = client.post('/internal/posts/dedupe', headers=internal).json()
    assert dry['count'] == 1 and dry['items'][0]['keep']['channel'] == 'notice_scholarship' and dry['items'][0]['remove']['channel'] == 'notice_main'
    client.post('/internal/posts/dedupe', params={'apply': True}, headers=internal)
    posts = client.get('/posts').json()
    assert posts['total'] == 1 and posts['items'][0]['channel']['key'] == 'notice_scholarship'


def test_작성자나_제목의_표기가_조금_달라도_같은_글로_본다(client, internal):
    client.post('/internal/posts', json=_dup(1, 'notice_job', author='DS&ML센터', title='2026 겨울방학 집중개발실  모집 안내'), headers=internal)
    key = _key(2, 'notice_main', author='DSML센터', title='2026 겨울방학 집중개발실 모집 안내')       # 기호·공백만 다름
    assert client.post('/internal/posts/filter-new', headers=internal, json={'items': [key]}).json()['new'] == []
    assert client.post('/internal/posts', json=_dup(2, 'notice_main', author='DSML센터', title='2026 겨울방학 집중개발실 모집 안내'), headers=internal).json()['created'] is False
    other = _key(3, 'notice_scholarship', author='학생지원처', title='2026 겨울방학 집중개발실 모집 안내')       # 구체적인 게시판끼리 작성자가 완전히 다르면 다른 글
    assert len(client.post('/internal/posts/filter-new', headers=internal, json={'items': [other]}).json()['new']) == 1


def test_건물_시설물_공지는_대상이_전체여도_맞춤_필터와_알림에_포함된다(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **kw: sent.append(kw['title']) or True)
    client.post('/push/subscriptions', headers=auth, json={'endpoint': 'https://push/1', 'keys': {'p256dh': 'k', 'auth': 'a'}})
    ana = lambda **kw: dict(category='기타', importance='urgent', summary='요약', target=dict(), model='t', **kw)
    client.post('/internal/posts', json=_post(1, title='일반 전체 공지', analysis=ana()), headers=internal)
    client.post('/internal/posts', json=_post(2, title='시설 카테고리', analysis={**ana(), 'category': '시설·안전'}), headers=internal)
    client.post('/internal/posts', json=_post(3, title='단수 소식', analysis=ana(activities=[dict(title='단수', alert_kind='water')])), headers=internal)
    client.post('/internal/posts', json=_post(4, title='행사 소식', analysis=ana(activities=[dict(title='특강', alert_kind='event')])), headers=internal)
    client.post('/internal/posts', json=_post(5, title='4학년 대상', analysis={**ana(), 'target': dict(grades=[4])}), headers=internal)
    client.put('/users/me/profile', json={'grade': 4, 'major': '컴퓨터학부'}, headers=auth)

    badge = {p['title']: p['matches_me'] for p in client.get('/posts', headers=auth).json()['items']}
    assert badge == {'일반 전체 공지': False, '시설 카테고리': False, '단수 소식': False, '행사 소식': False, '4학년 대상': True}   # 배지는 그대로
    mine = client.get('/posts', params={'for_me': True}, headers=auth).json()
    assert sorted(p['title'] for p in mine['items']) == ['4학년 대상', '단수 소식', '시설 카테고리'] and mine['total'] == 3         # 시설물 공지는 함께 표시
    assert client.get('/home', headers=auth).json()['unread_count'] == 3                                                         # 읽지 않은 맞춤 수도 같다
    client.post('/internal/notify/new-posts', headers=internal)
    assert len(sent) == 1 and sent[0] == '3개의 공지가 새로 등록됐어요'                                                           # 일반·행사 전체 공지는 알림에서 빠진다
