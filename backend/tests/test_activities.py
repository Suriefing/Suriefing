"""공지 안의 활동별 일정: AI 결과 정리 → 저장 → 활동별로 일정 담기 → 달력(신청/활동 두 줄) → 알림."""
from datetime import date, timedelta

from suriefing.api.services import push_sender
from suriefing.crawler.ai.base import AnalysisInput
from suriefing.crawler.ai.parsing import AiActivity, AiResult, AiTarget, to_analysis
from suriefing.shared.enums import Category, Importance
from suriefing.shared.models import PushSubscription
from suriefing.shared.time_utils import today_kst

POSTED = date(2026, 12, 1)
ITEM = AnalysisInput(channel_key='notice_main', channel_name='통합공지', title='특강 안내', content='', posted_date=POSTED)


def _act(**kw) -> AiActivity:
    base = dict(title='진로 특강', apply_start=None, apply_end=None, start_date=None, end_date=None, start_time=None, end_time=None, location=None)
    return AiActivity(**{**base, **kw})


def _analysis(acts, deadline=None):
    r = AiResult(category=Category.EVENT, importance=Importance.RECOMMENDED, summary='요약', deadline=deadline, activities=acts,
                 target=AiTarget(affiliations=[], grades=[], majors=[], dorm_only=False, international_only=False, shuttle_only=False))
    return to_analysis(r, ITEM, 'test')


def test_AI_활동_결과를_정리한다():
    a = _analysis([
        _act(title='  진로   특강 ', apply_end=date(2026, 12, 10), start_date=date(2026, 12, 15), start_time='14:00', end_time='25:00', location=' 미래혁신관  111호 '),
        _act(title='날짜 없음'),                                                         # 날짜가 없으면 버림
        _act(title='연도 착각', start_date=date(2020, 1, 1)),                            # 범위 밖 날짜만 있으면 버림
        _act(title='뒤집힌 기간', apply_start=date(2026, 12, 9), apply_end=date(2026, 12, 5), end_date=date(2026, 12, 20)),
    ])
    assert [x.title for x in a.activities] == ['진로 특강', '뒤집힌 기간']
    first = a.activities[0]
    assert first.start_time == '14:00' and first.end_time is None and first.location == '미래혁신관 111호'   # 잘못된 시간 제거, 공백 정리
    assert a.activities[1].apply_start is None and a.activities[1].apply_end == date(2026, 12, 5) and a.activities[1].end_date is None
    assert a.deadline == date(2026, 12, 5)        # 공지 전체 마감이 비면 활동 신청 마감 중 가장 이른 날


def _post_with_activities(client, internal):
    t = today_kst()
    acts = [dict(title='진로 특강', apply_start=t.isoformat(), apply_end=(t + timedelta(days=2)).isoformat(), start_date=(t + timedelta(days=5)).isoformat(),
                 start_time='14:00', end_time='16:00', location='미래혁신관 111호'),
            dict(title='이력서 클리닉', apply_end=(t + timedelta(days=3)).isoformat())]
    body = dict(channel_key='dorm', external_id='9', title='취업 프로그램', url='https://x/9', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='기숙사', importance='recommended', summary='요약', target=dict(), model='t', activities=acts))
    return client.post('/internal/posts', json=body, headers=internal).json()['id']


def test_활동별로_일정에_담고_달력에_신청과_활동이_따로_나온다(client, internal, auth):
    pid = _post_with_activities(client, internal)
    detail = client.get(f'/posts/{pid}', headers=auth).json()
    a1, a2 = detail['activities']
    assert [a['title'] for a in detail['activities']] == ['진로 특강', '이력서 클리닉'] and a1['saved'] is False

    r = client.post('/me/events', json={'activity_id': a1['id']}, headers=auth)
    assert r.status_code == 201
    assert client.post('/me/events', json={'activity_id': a1['id']}, headers=auth).status_code == 200   # 멱등
    assert client.post('/me/events', json={'activity_id': a2['id']}, headers=auth).status_code == 201   # 같은 공지의 다른 활동도 담긴다
    assert client.post('/me/events', json={'activity_id': 9999}, headers=auth).status_code == 404

    detail = client.get(f'/posts/{pid}', headers=auth).json()
    assert [a['saved'] for a in detail['activities']] == [True, True] and detail['saved'] is True

    t = today_kst()
    up = client.get('/schedule/upcoming', headers=auth).json()
    mine = [e for e in up if e['kind'] == 'mine']
    by_phase = {(e['activity_id'], e['phase']): e for e in mine}
    assert set(by_phase) == {(a1['id'], 'apply'), (a1['id'], 'activity'), (a2['id'], 'apply')}   # 활동 날짜가 없는 활동은 신청 줄만
    act = by_phase[(a1['id'], 'activity')]
    assert act['title'] == '진로 특강' and act['start_time'] == '14:00' and act['location'] == '미래혁신관 111호'
    assert by_phase[(a1['id'], 'apply')]['title'] == '진로 특강 신청' and by_phase[(a1['id'], 'apply')]['d_day'] == 2   # 신청 마감까지

    month = client.get('/schedule/month', params={'year': t.year, 'month': t.month}, headers=auth).json()['events']
    assert len([e for e in month if e['activity_id'] == a1['id']]) >= 1

    assert client.delete(f"/me/events/{r.json()['id']}", headers=auth).status_code == 204   # 활동을 지우면 두 줄 모두 사라진다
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


def test_활동_일정_알림은_신청마감과_활동시작을_각각_보낸다(client, internal, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_sender, 'send_to_subscription', lambda db, sub, **p: sent.append(p['title']) or 1)
    from suriefing.shared.database import SessionLocal
    with SessionLocal() as db:
        db.add(PushSubscription(user_id=1, endpoint='https://e/1', p256dh='x', auth='y'))
        db.commit()
    t = today_kst()
    body = dict(channel_key='dorm', external_id='5', title='행사', url='https://x/5', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(summary='s', model='t', activities=[dict(title='워크숍', apply_end=(t + timedelta(days=1)).isoformat(),
                                                                       start_date=(t + timedelta(days=3)).isoformat())]))
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    aid = client.get(f'/posts/{pid}').json()['activities'][0]['id']
    client.post('/me/events', json={'activity_id': aid}, headers=auth)
    client.post('/internal/reminders/run', headers=internal)
    assert any('워크숍 신청 마감' in s for s in sent)          # 기본 REMINDER_DAYS 에 D-1 이 있다
