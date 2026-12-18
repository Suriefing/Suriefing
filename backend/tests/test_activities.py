"""공지 안의 활동별 일정: AI 결과 정리 → 저장 → 활동별로 일정 담기 → 달력(신청/활동 두 줄) → 알림."""
from datetime import date, timedelta

import pytest
from suriefing.api.services import push_sender
from suriefing.crawler.ai.base import AnalysisInput
from suriefing.crawler.ai.parsing import AiActivity, AiResult, AiSession, AiTarget, to_analysis
from suriefing.shared.enums import Category, Importance
from suriefing.shared.models import PushSubscription
from suriefing.shared.time_utils import today_kst

POSTED = date(2026, 12, 1)
ITEM = AnalysisInput(channel_key='notice_main', channel_name='통합공지', title='특강 안내', content='행사 일정과 장소는 아래와 같으니 참고하여 참여하시기 바랍니다. ' * 2, posted_date=POSTED)


def _act(**kw) -> AiActivity:
    base = dict(title='진로 특강', start_date=None, end_date=None,
                start_time=None, end_time=None, location=None, alert_kind=None, buildings=[], sessions=[], is_primary=False)
    return AiActivity(**{**base, **kw})


def _analysis(acts):
    r = AiResult(category=Category.EVENT, importance=Importance.RECOMMENDED, summary='요약', buildings=[], activities=acts,
                 target=AiTarget(affiliations=[], statuses=[], grades=[], majors=[], dorm_only=False, international_only=False, shuttle_only=False))
    return to_analysis(r, ITEM, 'test')


def test_AI_활동_결과를_정리한다():
    a = _analysis([
        _act(title='  진로   특강 ', start_date=date(2026, 12, 15), start_time='14:00', end_time='25:00', location=' 미래혁신관  111호 '),
        _act(title='날짜 없음'),                                                         # 날짜가 없으면 버림
        _act(title='연도 착각', start_date=date(2020, 1, 1)),                            # 범위 밖 날짜만 있으면 버림
        _act(title='뒤집힌 기간', start_date=date(2026, 12, 9), end_date=date(2026, 12, 5)),
    ])
    assert [x.title for x in a.activities] == ['뒤집힌 기간', '진로 특강']          # 날짜순
    first = a.activities[1]
    assert first.start_time == '14:00' and first.end_time is None and first.location == '미래혁신관 111호'   # 잘못된 시간 제거, 공백 정리
    assert a.activities[0].end_date is None                                                                # 시작보다 빠른 종료일은 버림
    assert a.deadline is None                                                                              # 대표 활동이 없으면 마감일도 없다


def test_대표_활동의_끝나는_날이_공지의_마감일이다():
    a = _analysis([
        _act(title='재입학 신청', start_date=date(2026, 12, 10), end_date=date(2026, 12, 14), end_time='17:00', is_primary=True),
        _act(title='재입학 합격자 발표', start_date=date(2026, 12, 20)),
        _act(title='재입학생 등록금 납부', start_date=date(2026, 12, 22), end_date=date(2026, 12, 24), is_primary=True),   # 대표는 하나만
    ])
    assert [x.is_primary for x in a.activities] == [True, False, False]
    assert a.deadline == date(2026, 12, 14)
    one_day = _analysis([_act(title='접수', start_date=date(2026, 12, 11), is_primary=True)])
    assert one_day.deadline == date(2026, 12, 11)                                   # 하루짜리면 그날이 마감일


def test_대표_활동이_날짜가_없어_버려지면_대표도_없다():
    a = _analysis([_act(title='신청', is_primary=True), _act(title='발표', start_date=date(2026, 12, 20))])
    assert [x.title for x in a.activities] == ['발표'] and a.deadline is None and not any(x.is_primary for x in a.activities)


def test_대표_활동이_없으면_규칙_기반_마감일을_그대로_둔다():
    from suriefing.shared.schemas.ingest import Analysis
    assert Analysis(deadline=date(2026, 12, 5)).deadline == date(2026, 12, 5)


def test_활동은_시작일_순으로_정렬된다_마감일만_있으면_마감일_기준():
    a = _analysis([
        _act(title='집중개발실 사용 신청', end_date=date(2026, 12, 27)),                                         # 마감일만 있는 활동 → 12/27
        _act(title='집중개발실 사용 기간', start_date=date(2027, 1, 4), end_date=date(2027, 2, 26), start_time='10:00'),
        _act(title='집중개발실 배정 결과 안내', start_date=date(2026, 12, 29)),
        _act(title='설명회 오후', start_date=date(2026, 12, 29), start_time='15:00'),
        _act(title='설명회 오전', start_date=date(2026, 12, 29), start_time='10:00'),
    ])
    assert [x.title for x in a.activities] == ['집중개발실 사용 신청', '집중개발실 배정 결과 안내', '설명회 오전', '설명회 오후', '집중개발실 사용 기간']
    tie = _analysis([_act(title='가', start_date=date(2026, 12, 20)), _act(title='나', start_date=date(2026, 12, 20))])
    assert [x.title for x in tie.activities] == ['가', '나']                                  # 같은 날·시각이면 원래 순서


def test_이미_뒤섞여_저장된_활동도_응답에서는_날짜순이다(client, internal):
    from sqlalchemy import select
    from suriefing.shared.database import SessionLocal
    from suriefing.shared.models import PostActivity
    t = today_kst()
    acts = [dict(title='나중', start_date=(t + timedelta(days=9)).isoformat()), dict(title='먼저', start_date=(t + timedelta(days=1)).isoformat()),
            dict(title='중간', start_date=(t + timedelta(days=5)).isoformat())]
    body = dict(channel_key='dorm', external_id='31', title='순서', url='https://x/31', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='기숙사', importance='normal', summary='요약', target=dict(), model='t', activities=acts))
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    assert [a['title'] for a in client.get(f'/posts/{pid}').json()['activities']] == ['먼저', '중간', '나중']   # 저장 단계에서 정렬
    with SessionLocal() as db:                                                           # 정렬 규칙이 생기기 전에 저장된 순서를 흉내: sort_order 를 뒤집는다
        for i, row in enumerate(db.scalars(select(PostActivity).where(PostActivity.post_id == pid).order_by(PostActivity.sort_order.desc()))):
            row.sort_order = i
        db.commit()
    assert [a['title'] for a in client.get(f'/posts/{pid}').json()['activities']] == ['먼저', '중간', '나중']   # 응답 단계에서도 정렬


def test_정전_단수_세부_일정은_영향받는_건물이_없으면_버린다():
    sess = lambda d, b, wide=False: AiSession(start_date=date(2026, 12, d), end_date=date(2026, 12, d + 1), start_time=None, end_time=None, buildings=b, campus_wide=wide, label=None)
    water = _act(title='건물별 단수', alert_kind='water', sessions=[sess(23, ['제2공학관']), sess(24, []), sess(28, [], wide=True)])
    a = _analysis([water])
    s = a.activities[0].sessions
    assert [(x.start_date.day, x.buildings, x.campus_wide) for x in s] == [(23, ['제2공학관'], False), (28, [], True)]   # 건물도 본교 전체도 아닌 12/24 줄은 버림
    assert a.activities[0].start_date == date(2026, 12, 23)
    only_empty = _analysis([_act(title='단수', alert_kind='water', sessions=[sess(24, [])])])
    assert only_empty.activities == []                                                    # 남는 줄이 없으면 활동도 날짜가 없어 저장하지 않는다
    general = _analysis([_act(title='특강', sessions=[sess(24, []), sess(25, [])])])
    assert len(general.activities[0].sessions) == 2                                      # 소식이 아닌 일반 활동의 세부 일정은 건물이 없어도 날짜가 중요하니 그대로


def test_본문에_없는_날짜로_만든_활동은_버린다():
    from suriefing.crawler.ai.parsing import drop_unsupported, has_date_evidence
    from suriefing.shared.schemas.ingest import ActivityIn
    mk = lambda t, s, e=None: ActivityIn(title=t, start_date=s, end_date=e)
    body = '합격자 발표는 7월 중 예정입니다. 지원서 접수는 2026. 7. 1(수) ~ 8(수) 입니다. 활동 기간: 2026년 3월 ~ 8월. ' * 2
    acts = [mk('합격자 발표', date(2026, 7, 1), date(2026, 7, 31)),      # '7월 중 예정'을 월 전체로 바꾼 것 → 버림
            mk('활동', date(2026, 3, 1), date(2026, 8, 31)),              # '3월~8월'을 학기 처음~끝으로 채운 것 → 버림
            mk('지원서 접수', date(2026, 7, 1), date(2026, 7, 8)),         # 1일이지만 본문에 '7. 1' 이 있고 끝은 '~ 8(수)' → 유지
            mk('설명회', date(2026, 7, 15))]                              # 월 경계가 아닌 날짜는 근거를 따지지 않는다(본문이 충분할 때)
    assert [a.title for a in drop_unsupported(acts, '공지', body)] == ['지원서 접수', '설명회']
    # 본문이 거의 없으면 제목에 적힌 날짜만 믿는다
    assert drop_unsupported([mk('발표', date(2026, 11, 24))], '랭킹 TOP 50 발표', '') == []
    assert [a.title for a in drop_unsupported([mk('작업', date(2026, 7, 20))], '인증서 교체 작업 (7/20(월) 18:00)', '')] == ['작업']
    assert has_date_evidence('오리엔테이션 : 2026. 8. 26(수) ~ 31(월).', date(2026, 8, 31))      # '일' 없이 괄호로 끝나는 표기
    assert has_date_evidence('집합 교육 | 06 월 25( 목 ) ~ 07 월 01( 수 )', date(2026, 7, 1))
    assert not has_date_evidence('하반기 중 운영 예정', date(2026, 12, 31))


def test_분석_결과에서_모호한_날짜_활동이_빠지고_대표_활동은_근거가_있을_때만_남는다():
    item = AnalysisInput(channel_key='notice_main', channel_name='통합공지', title='교환학생 모집', posted_date=POSTED,
                         content='모집: 2026년 12월 2일 ~ 12월 9일. 합격자 발표는 12월 중 예정이며 자세한 사항은 추후 안내합니다. 문의는 국제교류팀으로 바랍니다.')
    r = AiResult(category=Category.EVENT, importance=Importance.RECOMMENDED, summary='요약', buildings=[],
                 activities=[_act(title='교환학생 신청', start_date=date(2026, 12, 2), end_date=date(2026, 12, 9), is_primary=True),
                             _act(title='합격자 발표', start_date=date(2026, 12, 1), end_date=date(2026, 12, 31))],
                 target=AiTarget(affiliations=[], statuses=[], grades=[], majors=[], dorm_only=False, international_only=False, shuttle_only=False))
    a = to_analysis(r, item, 'test')
    assert [x.title for x in a.activities] == ['교환학생 신청'] and a.deadline == date(2026, 12, 9)
    no_evidence = to_analysis(AiResult(category=Category.EVENT, importance=Importance.NORMAL, summary='요약', buildings=[], target=r.target,
                                       activities=[_act(title='신청', start_date=date(2026, 12, 1), end_date=date(2026, 12, 31), is_primary=True)]), item, 'test')
    assert no_evidence.activities == [] and no_evidence.deadline is None                 # 대표 활동이 버려지면 마감일도 없다


def test_세부_일정_제목은_정리하되_시설_소식의_줄에는_붙이지_않는다():
    sess = lambda d, label, b=(): AiSession(start_date=date(2026, 12, d), end_date=None, start_time=None, end_time=None, buildings=list(b), campus_wide=False, label=label)
    lecture = _act(title='오토캐드 기초특강', sessions=[sess(6, '  1차 ', ['미래혁신관']), sess(10, '2차', ['미래혁신관']), sess(12, '   ')])
    a = _analysis([lecture]).activities[0]
    assert [x.label for x in a.sessions] == ['1차', '2차', None]                           # 공백 정리, 빈 값은 None
    water = _act(title='물탱크 청소', alert_kind='water', sessions=[sess(6, '1차', ['제2공학관']), sess(10, '2차', ['사회관'])])
    assert [x.label for x in _analysis([water]).activities[0].sessions] == [None, None]    # 단수·정전 줄은 날짜·건물로 구분


def test_세부_일정_제목이_공지_응답과_일정_줄에_내려간다(client, internal, auth):
    t = today_kst()
    d = lambda n: (t + timedelta(days=n)).isoformat()
    acts = [dict(title='오토캐드 기초특강', sessions=[dict(start_date=d(3), end_date=d(5), label='1차'), dict(start_date=d(30), end_date=d(32), label='2차'),
                                                     dict(start_date=d(60))])]
    body = dict(channel_key='dorm', external_id='60', title='특강', url='https://x/60', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='기숙사', importance='normal', summary='요약', target=dict(), model='t', activities=acts))
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    act = client.get(f'/posts/{pid}').json()['activities'][0]
    assert [x['label'] for x in act['sessions']] == ['1차', '2차', None]
    client.post('/me/events', json={'activity_id': act['id']}, headers=auth)
    rows = sorted([e for e in client.get('/schedule/upcoming', headers=auth, params={'limit': 10}).json() if e.get('activity_id') == act['id']], key=lambda e: e['start_date'])
    assert [e['session_label'] for e in rows] == ['1차', '2차', None]
    assert all(e['title'] == '오토캐드 기초특강' for e in rows)                               # 일정(활동) 제목은 그대로, 줄 제목은 따로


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
    a1, a3, a2 = detail['activities']        # 날짜순: 신청(오늘) → 이력서 클리닉 신청(+3일) → 진로 특강(+5일)
    assert [a['title'] for a in detail['activities']] == ['진로 특강 신청', '이력서 클리닉 신청', '진로 특강'] and a1['saved'] is False
    assert 'apply_start' not in a1                                                                    # 신청 칸은 없다. 신청도 하나의 활동

    r = client.post('/me/events', json={'activity_id': a1['id']}, headers=auth)
    assert r.status_code == 201
    assert client.post('/me/events', json={'activity_id': a1['id']}, headers=auth).status_code == 200   # 멱등
    assert client.post('/me/events', json={'activity_id': a2['id']}, headers=auth).status_code == 201   # 같은 공지의 다른 활동도 담긴다
    assert client.post('/me/events', json={'activity_id': 9999}, headers=auth).status_code == 404

    detail = client.get(f'/posts/{pid}', headers=auth).json()
    assert [a['saved'] for a in detail['activities']] == [True, False, True] and detail['saved'] is False   # 대표 활동이 없는 공지는 활동을 담아도 공지 단위로는 담은 것이 아니다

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


def _recheck_post(client, internal, external_id='20', primary=True, deadline=None):
    """재입학처럼 한 가지 일을 신청 → 발표 → 납부로 나눈 공지. 신청이 대표 활동이다."""
    t = today_kst()
    acts = [dict(title='재입학 신청', start_date=t.isoformat(), end_date=(t + timedelta(days=4)).isoformat(), end_time='17:00', is_primary=primary),
            dict(title='재입학 합격자 발표', start_date=(t + timedelta(days=10)).isoformat()),
            dict(title='재입학생 등록금 납부', start_date=(t + timedelta(days=20)).isoformat(), end_date=(t + timedelta(days=22)).isoformat())]
    body = dict(channel_key='dorm', external_id=external_id, title='재입학 안내', url='https://x/r', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='학사', importance='required', summary='요약', deadline=deadline, target=dict(), model='t', activities=acts))
    return client.post('/internal/posts', json=body, headers=internal).json()['id']


def test_공지의_일정_추가는_대표_활동을_담고_마감일은_대표_활동의_끝나는_날이다(client, internal, auth):
    t = today_kst()
    pid = _recheck_post(client, internal, deadline=(t + timedelta(days=99)).isoformat())      # 보낸 마감일은 무시되고 대표 활동이 정한다
    detail = client.get(f'/posts/{pid}', headers=auth).json()
    assert detail['deadline'] == (t + timedelta(days=4)).isoformat() and detail['d_day'] == 4
    assert [a['is_primary'] for a in detail['activities']] == [True, False, False] and detail['saved'] is False

    r = client.post('/me/events', json={'post_id': pid}, headers=auth)
    assert r.status_code == 201 and r.json()['activity_id'] == detail['activities'][0]['id']
    assert r.json()['title'] == '재입학 신청' and r.json()['start_date'] == t.isoformat() and r.json()['end_date'] == (t + timedelta(days=4)).isoformat()
    again = client.post('/me/events', json={'post_id': pid}, headers=auth)
    assert again.status_code == 200 and again.json()['id'] == r.json()['id']                   # 멱등
    assert client.post('/me/events', json={'activity_id': detail['activities'][0]['id']}, headers=auth).json()['id'] == r.json()['id']   # 활동 버튼과 같은 일정

    detail = client.get(f'/posts/{pid}', headers=auth).json()
    assert detail['saved'] is True and detail['saved_event_id'] == r.json()['id'] and detail['activities'][0]['saved'] is True
    assert len([e for e in client.get('/me/events', headers=auth).json()]) == 1                  # 두 갈래로 나뉘지 않는다


def test_대표_활동이_없으면_공지_단위_일정은_마감일로_담긴다(client, internal, auth):
    t = today_kst()
    pid = _recheck_post(client, internal, primary=False, deadline=(t + timedelta(days=3)).isoformat())   # 규칙 기반 분석처럼 마감일만 온 경우
    detail = client.get(f'/posts/{pid}', headers=auth).json()
    assert detail['deadline'] == (t + timedelta(days=3)).isoformat() and not any(a['is_primary'] for a in detail['activities'])
    r = client.post('/me/events', json={'post_id': pid}, headers=auth)
    assert r.status_code == 201 and r.json()['activity_id'] is None and r.json()['start_date'] == (t + timedelta(days=3)).isoformat()


def test_대표_활동이_생기기_전에_공지로_담은_일정이_있으면_그것을_돌려준다(client, internal, auth):
    t = today_kst()
    pid = _recheck_post(client, internal, primary=False, deadline=(t + timedelta(days=3)).isoformat())
    old = client.post('/me/events', json={'post_id': pid}, headers=auth).json()
    _recheck_post(client, internal)                                                             # 같은 공지를 다시 분석해 대표 활동이 생김
    again = client.post('/me/events', json={'post_id': pid}, headers=auth)
    assert again.status_code == 200 and again.json()['id'] == old['id']
    assert client.get(f'/posts/{pid}', headers=auth).json()['saved_event_id'] == old['id']


def _single_post(client, internal, external_id, acts):
    t = today_kst()
    body = dict(channel_key='dorm', external_id=external_id, title='학술대회 안내', url=f'https://x/{external_id}', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='기숙사', importance='normal', summary='요약', target=dict(), model='t', activities=acts))
    return client.post('/internal/posts', json=body, headers=internal).json()['id']


def test_활동이_하나뿐이면_신청이_아니어도_공지의_일정_추가가_그_활동을_담는다(client, internal, auth):
    t = today_kst()
    day = (t + timedelta(days=5)).isoformat()
    pid = _single_post(client, internal, '40', [dict(title='추계학술발표대회', start_date=day, start_time='09:30', end_time='18:00', location='미래혁신관')])
    detail = client.get(f'/posts/{pid}', headers=auth).json()
    act = detail['activities'][0]
    assert detail['deadline'] is None and act['is_primary'] is False               # 행사일이 마감일이 되지는 않는다
    assert detail['schedule_activity_id'] == act['id'] and detail['saved'] is False

    r = client.post('/me/events', json={'post_id': pid}, headers=auth)
    assert r.status_code == 201 and r.json()['activity_id'] == act['id'] and r.json()['title'] == '추계학술발표대회' and r.json()['start_time'] == '09:30'
    assert client.post('/me/events', json={'activity_id': act['id']}, headers=auth).json()['id'] == r.json()['id']   # 활동 줄 버튼과 같은 일정
    detail = client.get(f'/posts/{pid}', headers=auth).json()
    assert detail['saved'] is True and detail['saved_event_id'] == r.json()['id'] and detail['activities'][0]['saved'] is True


def test_활동이_여럿이고_대표_활동이_없으면_공지의_일정_추가는_없다(client, internal, auth):
    t = today_kst()
    pid = _single_post(client, internal, '41', [dict(title='특강 A', start_date=(t + timedelta(days=3)).isoformat()),
                                                dict(title='특강 B', start_date=(t + timedelta(days=4)).isoformat())])
    assert client.get(f'/posts/{pid}', headers=auth).json()['schedule_activity_id'] is None
    assert client.post('/me/events', json={'post_id': pid}, headers=auth).status_code == 422   # 날짜가 없어 공지 단위로는 담을 수 없다
    none = _single_post(client, internal, '42', [])
    assert client.get(f'/posts/{none}').json()['schedule_activity_id'] is None                   # 활동이 없으면 null(비로그인도 내려간다)


def test_대표_활동이_있으면_하나가_아니어도_그_활동이_공지의_일정_추가다(client, internal, auth):
    pid = _recheck_post(client, internal, external_id='43')
    detail = client.get(f'/posts/{pid}').json()
    assert detail['schedule_activity_id'] == next(a['id'] for a in detail['activities'] if a['is_primary'])


def _water_sessions_post(client, internal, external_id):
    t = today_kst()
    d = lambda n: (t + timedelta(days=n)).isoformat()
    acts = [dict(title='건물별 단수', alert_kind='water', sessions=[
        dict(start_date=d(3), end_date=d(4), buildings=['제2공학관']), dict(start_date=d(6), end_date=d(7), buildings=['중앙도서관']),
        dict(start_date=d(9), end_date=d(10), buildings=['사회관'])])]
    body = dict(channel_key='dorm', external_id=external_id, title='물탱크 청소', url=f'https://x/{external_id}', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(category='기숙사', importance='normal', summary='요약', target=dict(), model='t', activities=acts))
    return client.post('/internal/posts', json=body, headers=internal).json()['id'], d


def test_세부_일정_중_선택한_것만_일정에_담는다(client, internal, auth):
    pid, d = _water_sessions_post(client, internal, '50')
    act = client.get(f'/posts/{pid}').json()['activities'][0]
    ids = [x['id'] for x in act['sessions']]
    assert len(ids) == 3 and all(isinstance(i, int) for i in ids)                       # 세부 일정 id 가 응답에 있다

    assert client.post('/me/events', json={'activity_id': act['id'], 'session_ids': [999]}, headers=auth).status_code == 422   # 이 활동의 세부 일정이 아님
    assert client.post('/me/events', json={'activity_id': act['id'], 'session_ids': []}, headers=auth).status_code == 422      # 빈 선택
    r = client.post('/me/events', json={'activity_id': act['id'], 'session_ids': [ids[0], ids[2]]}, headers=auth)
    assert r.status_code == 201
    assert r.json()['start_date'] == d(3)                                              # 응답은 첫 줄(세부 일정이 있는 일정은 줄마다 표시)
    rows = [e for e in client.get('/schedule/upcoming', headers=auth).json() if e.get('activity_id') == act['id']]
    assert sorted((e['start_date'], e['buildings'][0]['name']) for e in rows) == [(d(3), '제2공학관'), (d(9), '사회관')]   # 달력에는 고른 줄만
    assert r.json()['session_ids'] == [ids[0], ids[2]]
    detail = client.get(f'/posts/{pid}', headers=auth).json()['activities'][0]
    assert detail['saved'] and detail['saved_session_ids'] == [ids[0], ids[2]]          # 공지 응답에 담긴 세부 일정이 내려온다(체크 표시용)
    assert client.get(f'/posts/{pid}').json()['activities'][0]['saved_session_ids'] is None   # 비로그인은 null


def test_이미_담은_활동은_세부_일정을_다시_골라_바꾼다(client, internal, auth):
    pid, d = _water_sessions_post(client, internal, '52')
    act = client.get(f'/posts/{pid}').json()['activities'][0]
    ids = [x['id'] for x in act['sessions']]
    first = client.post('/me/events', json={'activity_id': act['id'], 'session_ids': [ids[0]]}, headers=auth)
    assert first.status_code == 201
    kept = client.post('/me/events', json={'activity_id': act['id']}, headers=auth)             # session_ids 가 없으면 그대로
    assert kept.status_code == 200 and kept.json()['session_ids'] == [ids[0]]
    changed = client.post('/me/events', json={'activity_id': act['id'], 'session_ids': [ids[1], ids[2]]}, headers=auth)
    assert changed.status_code == 200 and changed.json()['id'] == first.json()['id']           # 같은 일정을 바꾼다
    rows = [e for e in client.get('/schedule/upcoming', headers=auth).json() if e.get('activity_id') == act['id']]
    assert sorted(e['start_date'] for e in rows) == [d(6), d(9)]                                # 달력도 새 선택으로
    assert client.post('/me/events', json={'activity_id': act['id'], 'session_ids': []}, headers=auth).status_code == 422     # 빈 선택은 삭제로
    detail = client.get(f'/posts/{pid}', headers=auth).json()['activities'][0]
    assert detail['saved_session_ids'] == [ids[1], ids[2]]


def test_세부_일정을_고르지_않으면_전체를_담고_세부_일정이_없는_활동은_고를_수_없다(client, internal, auth):
    pid, d = _water_sessions_post(client, internal, '51')
    act = client.get(f'/posts/{pid}').json()['activities'][0]
    assert client.post('/me/events', json={'activity_id': act['id']}, headers=auth).status_code == 201
    rows = [e for e in client.get('/schedule/upcoming', headers=auth).json() if e.get('activity_id') == act['id']]
    assert len(rows) == 3
    plain = _post_with_activities(client, internal)
    one = client.get(f'/posts/{plain}').json()['activities'][0]
    assert client.post('/me/events', json={'activity_id': one['id'], 'session_ids': [1]}, headers=auth).status_code == 422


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
    return AiSession(**{**dict(start_date=None, end_date=None, start_time=None, end_time=None, buildings=[], campus_wide=False, label=None), **kw})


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
    # 캠퍼스 소식 = 본교 전체 소식 + 모든 건물 소식(수동 소식 포함). 같은 소식은 한 번만, 어느 건물인지는 buildings
    water = [a for a in campus if a['kind'] == 'water']
    wide = [a for a in water if a['campus_wide']]
    assert len(wide) == 1 and wide[0]['location'] == '본교 전체' and wide[0]['buildings'] == []
    by_building = {a['start_date']: sorted(b['name'] for b in a['buildings']) for a in water if not a['campus_wide']}
    assert sorted(sum(by_building.values(), [])) == sorted(['디자인앤아트대학', '제2공학관', '중앙도서관'])       # 건물 소식도 포함
    assert [(a['start_date'], a['kind']) for a in campus] == sorted((a['start_date'], a['kind']) for a in campus)   # 날짜순


def test_소식은_활동의_장소에_있는_건물에만_붙는다(client, internal):
    t = today_kst()
    body = dict(channel_key='notice_main', external_id='638', title='뉴스레터', url='https://x/638', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                content='지능형SW융합대학 6.8%, 인문사회융합대학 33.3% 미래혁신관 2층 로비에서 전시',
                analysis=dict(summary='s', model='t', activities=[
                    dict(title='아카이브 갤러리', start_date=(t + timedelta(days=2)).isoformat(), end_date=(t + timedelta(days=9)).isoformat(),
                         location='미래혁신관 2층 로비', alert_kind='event'),
                    dict(title='지도교수 세미나', start_date=(t + timedelta(days=1)).isoformat(), start_time='16:00', location='인문사회융합대학 103호'),
                    dict(title='온라인 강의', start_date=t.isoformat(), location='수원대학교 캔버스 이러닝')]))
    pid_main = client.post('/internal/posts', json=body, headers=internal).json()['id']
    b = {x['name']: x['alerts'] for x in client.get('/buildings').json()}
    assert [a['activity_title'] for a in b['미래혁신관']] == ['아카이브 갤러리'] and b['미래혁신관'][0]['kind'] == 'event'
    assert b['인문사회융합대학'] == []                      # 소식(alert_kind)이 아닌 일반 활동은 장소가 건물이어도 맵에 올리지 않는다
    assert b['지능형SW융합대학'] == []                      # 본문에 이름만 나온 건물에는 붙지 않는다
    assert [a['activity_title'] for a in client.get('/campus/alerts').json() if a['post_id'] == pid_main] == ['아카이브 갤러리']   # 건물 소식도 캠퍼스 소식에 포함, 장소를 못 찾은 일반 활동은 올리지 않는다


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
    campus = client.get('/campus/alerts').json()
    assert [a['activity_title'] for a in campus] == ['축제']                                  # 공사(수동 소식)는 캠퍼스 소식에서 빠진다
    b = {x['name']: [a['activity_title'] for a in x['alerts']] for x in client.get('/buildings').json()}
    assert b['사회관'] == ['환경개선공사'] and b['제1공학관'] == ['환경개선공사']              # 건물 소식에는 그대로 나온다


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
    a = _analysis([_act(title='열람실 개방', start_date=date(2026, 12, 2), alert_kind='open')]).activities[0]
    assert a.alert_kind == 'open'


# ── 공지 ↔ 건물 연결: AI 가 뽑은 건물 ───────────────────────────────


def _post_with_buildings(client, internal, ext, title, content, buildings, channel='notice_main', activities=()):
    t = today_kst()
    analysis = dict(summary='s', model='claude:test', activities=list(activities))
    if buildings is not None:
        analysis['buildings'] = buildings
    body = dict(channel_key=channel, external_id=ext, title=title, url=f'https://x/{ext}', content=content, posted_at=f'{t.isoformat()}T09:00:00+09:00', analysis=analysis)
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    return sorted(b['name'] for b in client.get(f'/posts/{pid}').json()['buildings'])


def test_AI가_뽑은_건물로_공지와_건물을_연결한다(client, internal):
    t = today_kst()
    # 본문에 단과대학 이름이 나열돼도 AI 가 건물을 비워 보내면 연결하지 않는다
    assert _post_with_buildings(client, internal, '521', '전공배정 안내', '인문사회융합대학, 경영공학대학, 지능형SW융합대학', []) == []
    # AI 가 뽑은 건물만 연결(별칭·띄어쓰기 허용, 목록에 없는 이름은 버림)
    assert _post_with_buildings(client, internal, '638', '뉴스레터', '인문사회융합대학(33.3%)', ['미래혁신관', '2 공학관', '없는건물']) == ['미래혁신관', '제2공학관']
    # 세부 일정·활동의 건물은 공지의 관련 건물에 합치지 않는다(공지와 활동은 각각 판단한 값 그대로)
    sess = dict(title='단수', alert_kind='water', sessions=[dict(start_date=t.isoformat(), buildings=['사회관'])])
    assert _post_with_buildings(client, internal, '2', '단수 안내', '본문', ['제1공학관'], activities=[sess]) == ['제1공학관']
    # 채널 기본 건물은 항상 포함
    assert _post_with_buildings(client, internal, '3', '퇴사 안내', '본문', ['중앙도서관'], channel='dorm') == ['기숙사', '중앙도서관']


def test_AI가_아닌_분석은_이름_매칭으로_건물을_찾는다(client, internal):
    # buildings 를 보내지 않으면(규칙 기반 분석) 제목·본문의 이름으로 찾는다
    assert _post_with_buildings(client, internal, '9', '제2공학관 공사', '사회관 인근', None) == ['사회관', '제2공학관']


def test_원문만_다시_저장해도_기존_건물_연결은_유지한다(client, internal):
    first = _post_with_buildings(client, internal, '7', '행사 안내', '본문', ['미래혁신관'])
    assert first == ['미래혁신관']
    t = today_kst()
    body = dict(channel_key='notice_main', external_id='7', title='행사 안내(수정)', url='https://x/7', content='수정된 본문 인문사회융합대학', posted_at=f'{t.isoformat()}T09:00:00+09:00')
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']       # 분석 없이 원문만
    assert sorted(b['name'] for b in client.get(f'/posts/{pid}').json()['buildings']) == ['미래혁신관']


def test_공지의_관련_건물과_활동의_관련_건물은_따로_저장된다(client, internal):
    t = today_kst()
    acts = [dict(title='세미나', start_date=t.isoformat(), location='인문사회융합대학 103호', buildings=['인문사회융합대학'], alert_kind='event'),
            dict(title='갤러리', start_date=t.isoformat(), location='미래혁신관 2층 로비', buildings=['미래혁신관', '없는건물'], alert_kind='event'),
            dict(title='신청', start_date=t.isoformat())]                       # 건물과 무관한 활동
    body = dict(channel_key='notice_main', external_id='638', title='뉴스레터', url='https://x/638', posted_at=f'{t.isoformat()}T09:00:00+09:00', content='본문',
                analysis=dict(summary='s', model='claude:test', buildings=['미래혁신관'], activities=acts))
    pid = client.post('/internal/posts', json=body, headers=internal).json()['id']
    detail = client.get(f'/posts/{pid}').json()
    assert [b['name'] for b in detail['buildings']] == ['미래혁신관']                 # 공지의 관련 건물: AI 가 공지 단위로 뽑은 것만
    by = {a['title']: a for a in detail['activities']}
    assert [b['name'] for b in by['세미나']['buildings']] == ['인문사회융합대학']        # 활동의 관련 건물: 활동마다 따로
    assert by['세미나']['location'] == '인문사회융합대학 103호'                          # 장소 문구(location)와 건물(buildings)은 다른 필드
    assert [b['name'] for b in by['갤러리']['buildings']] == ['미래혁신관'] and by['신청']['buildings'] == []
    alerts = {b['name']: [a['activity_title'] for a in b['alerts']] for b in client.get('/buildings').json()}
    assert alerts['인문사회융합대학'] == ['세미나'] and alerts['미래혁신관'] == ['갤러리']   # 맵의 활동 소식은 활동의 건물 기준


def test_장소가_없는_소식도_활동의_관련_건물에_붙는다(client, internal):
    t = today_kst()
    acts = [dict(title='기숙사 통금 해제', start_date=t.isoformat(), alert_kind='open', buildings=['기숙사']),
            dict(title='열람실 24시간 개방', start_date=t.isoformat(), alert_kind='open', buildings=['중앙도서관'], location='도서관 자유열람실')]
    body = dict(channel_key='dorm', external_id='925', title='통금 안내', url='https://x/925', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                analysis=dict(summary='s', model='claude:test', buildings=['기숙사', '중앙도서관'], activities=acts))
    client.post('/internal/posts', json=body, headers=internal)
    alerts = {b['name']: [a['activity_title'] for a in b['alerts']] for b in client.get('/buildings').json()}
    assert alerts['기숙사'] == ['기숙사 통금 해제'] and alerts['중앙도서관'] == ['열람실 24시간 개방']   # 통금 해제가 도서관에 붙지 않는다


def test_활동_건물과_장소를_못_찾으면_공지의_건물이_하나일_때만_붙인다(client, internal):
    t = today_kst()
    def post(ext, title, post_buildings, channel='notice_main'):
        body = dict(channel_key=channel, external_id=ext, title=title, url=f'https://x/{ext}', content='본문', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                    analysis=dict(summary='s', model='claude:test', buildings=post_buildings,
                                  activities=[dict(title=f'{title} 개방', start_date=t.isoformat(), alert_kind='open')]))   # 활동 건물·장소 없음
        client.post('/internal/posts', json=body, headers=internal)
    post('1', '한 곳', ['제2공학관'])                       # 공지의 건물이 하나 → 그 건물에 붙음
    post('2', '두 곳', ['기숙사', '중앙도서관'])             # 둘 이상 → 어느 쪽인지 몰라 어디에도 붙지 않음
    post('3', '없음', [])                                   # 건물이 하나도 없음 → 캠퍼스 전체 소식
    alerts = {b['name']: [a['activity_title'] for a in b['alerts']] for b in client.get('/buildings').json()}
    assert alerts['제2공학관'] == ['한 곳 개방']
    assert alerts['기숙사'] == [] and alerts['중앙도서관'] == []
    campus = client.get('/campus/alerts').json()
    assert campus == []                                                                                # 개방은 캠퍼스 소식에 안 나온다
    b = {x['name']: [a['activity_title'] for a in x['alerts']] for x in client.get('/buildings').json()}
    assert b['제2공학관'] == ['한 곳 개방']                                                             # 공지의 건물이 하나면 그 건물 소식


def test_개방은_도서관과_기숙사에만_쓴다():
    a = _analysis([
        _act(title='열람실 24시간 개방', start_date=date(2026, 12, 2), alert_kind='open', buildings=['중앙도서관'], location='도서관 자유열람실'),
        _act(title='기숙사 통금 해제', start_date=date(2026, 12, 3), alert_kind='open', buildings=['기숙사']),
        _act(title='통금 연장', start_date=date(2026, 12, 4), alert_kind='open'),                                  # 건물 없음 + 제목에도 단서 없음 → 소식 아님
        _act(title='집중개발실 사용', start_date=date(2026, 12, 28), alert_kind='open', buildings=['미래혁신관'], location='미래혁신관 523호'),
        _act(title='정전', start_date=date(2026, 12, 5), alert_kind='power', buildings=['미래혁신관']),             # 다른 종류는 건드리지 않는다
    ])
    kinds = {x.title: x.alert_kind for x in a.activities}
    assert kinds == {'열람실 24시간 개방': 'open', '기숙사 통금 해제': 'open', '통금 연장': None, '집중개발실 사용': None, '정전': 'power'}


# ── 같은 소식 중복 제거(재공지) ───────────────────────────────────


@pytest.fixture(autouse=False)
def no_manual_alerts(monkeypatch):
    from suriefing.api.services import building_service
    monkeypatch.setattr(building_service, 'MANUAL_ALERTS', [])      # 수동 소식(환경개선공사)이 끼지 않게 한다


def _outage_post(client, internal, ext, days_ago, title, *, activity='정전', day_offset=3, sessions=None):
    t = today_kst()
    d = (t + timedelta(days=day_offset)).isoformat()
    sess = sessions if sessions is not None else [dict(start_date=d, campus_wide=True)]
    body = dict(channel_key='notice_main', external_id=ext, title=title, url=f'https://x/{ext}', content='본문',
                posted_at=f'{(t - timedelta(days=days_ago)).isoformat()}T09:00:00+09:00',
                analysis=dict(summary='s', model='t', activities=[dict(title=activity, alert_kind='power', sessions=sess)]))
    return client.post('/internal/posts', json=body, headers=internal).json()['id']


def test_재공지로_같은_소식이_여러_공지에_있으면_가장_최근_공지의_것만_남긴다(client, internal, no_manual_alerts):
    old = _outage_post(client, internal, '586', 20, '본교 전체 정전 공지')
    new = _outage_post(client, internal, '610', 5, '본교 전체 정전 재공지')
    alerts = client.get('/campus/alerts').json()
    assert [(a['activity_title'], a['post_id']) for a in alerts] == [('정전', new)]                  # 최신 공지(재공지)만
    assert old != new
    # 저장 순서가 반대여도(옛 공지를 나중에 저장) 게시 시각이 최근인 공지가 남는다
    client2_new = _outage_post(client, internal, '700', 2, '다른 정전 재재공지', day_offset=8)
    client2_old = _outage_post(client, internal, '701', 9, '다른 정전 공지', day_offset=8)
    later = [a for a in client.get('/campus/alerts').json() if a['start_date'] == (today_kst() + timedelta(days=8)).isoformat()]
    assert [a['post_id'] for a in later] == [client2_new] and client2_old != client2_new


def test_제목이_표기만_다르면_같은_소식이고_다른_소식은_합치지_않는다(client, internal, no_manual_alerts):
    _outage_post(client, internal, '1', 10, '정전 안내', activity='전체 정전')
    keep = _outage_post(client, internal, '2', 3, '정전 재안내', activity='전체  정전!')                 # 공백·기호만 다름
    _outage_post(client, internal, '3', 4, '다른 안내', activity='전기 점검')                           # 정전은 제목이 달라도 같은 날·같은 범위면 같은 소식
    _outage_post(client, internal, '4', 4, '날짜 다른 안내', activity='전체 정전', day_offset=6)          # 날짜가 다름 → 별개
    alerts = client.get('/campus/alerts').json()
    assert sorted((a['activity_title'], a['start_date']) for a in alerts) == sorted([
        ('전체  정전!', (today_kst() + timedelta(days=3)).isoformat()), ('전체 정전', (today_kst() + timedelta(days=6)).isoformat())])
    assert [a['post_id'] for a in alerts if a['activity_title'] == '전체  정전!'] == [keep]


def test_범위가_다른_같은_날_소식은_합치지_않는다(client, internal, no_manual_alerts):
    d = (today_kst() + timedelta(days=3)).isoformat()
    full = [dict(start_date=d, campus_wide=True), dict(start_date=d, buildings=['사회관'])]      # 본교 전체 줄 + 사회관 줄
    _outage_post(client, internal, '586', 20, '정전 공지', sessions=full)
    new = _outage_post(client, internal, '610', 5, '정전 재공지')                                  # 재공지에는 본교 전체 줄만 있다
    alerts = client.get('/campus/alerts').json()
    wide = [a for a in alerts if a['campus_wide']]
    assert [a['post_id'] for a in wide] == [new]                                                    # 본교 전체 줄은 중복 → 최신 것 하나
    only = [a for a in alerts if not a['campus_wide']]
    assert len(only) == 1 and [b['name'] for b in only[0]['buildings']] == ['사회관']                # 사회관 줄은 별개의 정보라 그대로
    b = {x['name']: x['alerts'] for x in client.get('/buildings').json()}
    assert len(b['사회관']) == 1


def test_캠퍼스_소식은_행사_단수_정전만_보여준다(client, internal, no_manual_alerts):
    t = today_kst()
    d = t.isoformat()
    acts = [dict(title='정전', start_date=d, alert_kind='power', buildings=['제2공학관']), dict(title='단수', start_date=d, alert_kind='water', buildings=['제2공학관']),
            dict(title='특강', start_date=d, alert_kind='event', buildings=['제2공학관']), dict(title='공사', start_date=d, alert_kind='construction', buildings=['제2공학관']),
            dict(title='열람실 개방', start_date=d, alert_kind='open', buildings=['중앙도서관']), dict(title='인터넷 장애', start_date=d, alert_kind='network', buildings=['제2공학관'])]
    body = dict(channel_key='notice_main', external_id='1', title='여러 소식', url='https://x/1', posted_at=f'{d}T09:00:00+09:00',
                analysis=dict(summary='s', model='t', buildings=['제2공학관'], activities=acts))
    client.post('/internal/posts', json=body, headers=internal)
    assert sorted(a['kind'] for a in client.get('/campus/alerts').json()) == ['event', 'power', 'water']      # 공사·개방·인터넷은 캠퍼스 소식에서 빠진다
    b = {x['name']: sorted(a['kind'] for a in x['alerts']) for x in client.get('/buildings').json()}
    assert b['제2공학관'] == ['construction', 'event', 'network', 'power', 'water'] and b['중앙도서관'] == ['open']   # 건물별 소식에는 모두 나온다


def test_같은_개방이_기숙사_공지와_도서관_공지에_있으면_제목이_달라도_하나만_남긴다(client, internal, no_manual_alerts):
    t = today_kst()
    def post(ext, channel, title, activity, days_ago):
        body = dict(channel_key=channel, external_id=ext, title=title, url=f'https://x/{ext}', posted_at=f'{(t - timedelta(days=days_ago)).isoformat()}T09:00:00+09:00',
                    analysis=dict(summary='s', model='t', activities=[dict(title=activity, start_date=t.isoformat(), end_date=(t + timedelta(days=4)).isoformat(),
                                                                           start_time='08:00', alert_kind='open', buildings=['중앙도서관'])]))
        return client.post('/internal/posts', json=body, headers=internal).json()['id']
    post('925', 'dorm', '기숙사 통금 안내', '도서관 열람실 24시간 개방', 3)
    newer = post('889', 'library', '도서관 열람 안내', '열람실 24시간 운영', 1)                  # 제목이 다르지만 같은 날·시각·건물
    alerts = {x['name']: x['alerts'] for x in client.get('/buildings').json()}['중앙도서관']
    assert [(a['activity_title'], a['post_id']) for a in alerts] == [('열람실 24시간 운영', newer)]    # 최근 공지 하나만
    # 행사는 같은 날 같은 건물에서 서로 다른 행사가 열릴 수 있어 제목이 다르면 합치지 않는다
    for ext, title in (('11', 'AI 진로 특강'), ('12', '성과 공유회')):
        client.post('/internal/posts', json=dict(channel_key='notice_main', external_id=ext, title=title, url=f'https://x/{ext}', posted_at=f'{t.isoformat()}T09:00:00+09:00',
                    analysis=dict(summary='s', model='t', activities=[dict(title=title, start_date=t.isoformat(), alert_kind='event', buildings=['미래혁신관'])])), headers=internal)
    events = {x['name']: sorted(a['activity_title'] for a in x['alerts']) for x in client.get('/buildings').json()}['미래혁신관']
    assert events == ['AI 진로 특강', '성과 공유회']


def test_세부_일정_id가_없는_예전_일정은_전체를_담은_것으로_본다():
    from types import SimpleNamespace as N
    from suriefing.api.services.post_presenter import UserPostState, _saved_session_ids
    act = N(id=7, sessions=[N(id=1), N(id=2), N(id=3)])
    assert _saved_session_ids(act, None) is None
    assert _saved_session_ids(act, UserPostState()) is None                                                    # 담지 않음
    assert _saved_session_ids(act, UserPostState(saved_activities={7: 1})) == [1, 2, 3]                         # id 를 저장하기 전에 담은 일정
    assert _saved_session_ids(act, UserPostState(saved_activities={7: 1}, saved_sessions={7: [3, 1, 99]})) == [1, 3]   # 사라진 세부 일정은 뺀다
    assert _saved_session_ids(N(id=8, sessions=[]), UserPostState(saved_activities={8: 2})) is None             # 세부 일정이 없는 활동
