"""활동은 일정 하나: 신청 기간(apply_*)을 별도 활동으로 분리하고 apply_* · activity_start/end 컬럼 삭제

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-15 12:00:00.000000

기존 데이터는 이렇게 옮긴다.
- 신청 기간만 있는 활동: 그 활동을 신청 기간 일정으로 바꾼다(제목에 '신청'이 없으면 붙인다).
- 신청 기간과 활동 일정이 같이 있는 활동: 신청 기간을 새 활동(바로 앞 순서)으로 떼어낸다.
- 담은 일정(user_events)도 같은 방식으로 나눈다(신청 줄은 새 일정 행으로).
downgrade 는 컬럼만 되살린다(분리한 활동·일정은 합치지 않는다).
"""
import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _apply_title(title: str) -> str:
    return (title if '신청' in title else f'{title} 신청')[:100]


def _apply_span(r) -> dict:
    """신청 기간 → 일정의 (start_date, end_date, start_time, end_time). 마감일만 있으면 start_date 는 비우고 end_date·end_time 만 쓴다."""
    if r['apply_start']:
        end = r['apply_end'] if r['apply_end'] and r['apply_end'] != r['apply_start'] else None
        return dict(start_date=r['apply_start'], end_date=end, start_time=r['apply_start_time'], end_time=r['apply_end_time'] if r['apply_end'] else None)
    return dict(start_date=None, end_date=r['apply_end'], start_time=None, end_time=r['apply_end_time'])


def upgrade() -> None:
    bind = op.get_bind()

    # 1. 활동
    moved: dict[int, tuple[int, bool]] = {}      # 기존 활동 id → (신청 일정이 된 활동 id, 제자리 변환 여부)
    acts = bind.execute(sa.text('SELECT * FROM post_activities WHERE apply_start IS NOT NULL OR apply_end IS NOT NULL')).mappings().all()
    for a in acts:
        span, title = _apply_span(a), _apply_title(a['title'])
        if a['start_date'] is None:               # 신청 기간만 있던 활동: 제자리에서 신청 일정으로
            bind.execute(sa.text('UPDATE post_activities SET title=:t, start_date=:s, end_date=:e, start_time=:st, end_time=:et WHERE id=:id'),
                         dict(t=title, s=span['start_date'], e=span['end_date'], st=span['start_time'], et=span['end_time'], id=a['id']))
            moved[a['id']] = (a['id'], True)
        else:                                     # 둘 다 있던 활동: 신청 기간을 앞 순서의 새 활동으로
            res = bind.execute(sa.text('INSERT INTO post_activities (post_id, sort_order, title, start_date, end_date, start_time, end_time) '
                                       'VALUES (:p, :o, :t, :s, :e, :st, :et)'),
                               dict(p=a['post_id'], o=a['sort_order'] - 1, t=title, s=span['start_date'], e=span['end_date'],
                                    st=span['start_time'], et=span['end_time']))
            moved[a['id']] = (res.lastrowid, False)

    # 2. 담은 일정
    evs = bind.execute(sa.text('SELECT * FROM user_events WHERE apply_start IS NOT NULL OR apply_end IS NOT NULL')).mappings().all()
    for e in evs:
        span, title = _apply_span(e), _apply_title(e['title'])
        if span['start_date'] is None:            # 담은 일정은 마감일·마감 시각을 시작일·시작 시각으로 둔다
            span = dict(span, start_date=span['end_date'], end_date=None, start_time=span['end_time'], end_time=None)
        new_act, in_place = moved.get(e['activity_id'], (None, False))
        if e['activity_start'] is None:           # 신청 줄만 남은 일정: 제자리 변환
            bind.execute(sa.text('UPDATE user_events SET title=:t, start_date=:s, end_date=:e, start_time=:st, end_time=:et, location=NULL, sessions=NULL '
                                 'WHERE id=:id'), dict(t=title, s=span['start_date'], e=span['end_date'], st=span['start_time'], et=span['end_time'], id=e['id']))
            continue
        # 활동 줄은 남기고(전체 기간을 활동 기간으로 다시 맞춤) 신청 줄을 새 일정으로 뗀다
        sessions = json.loads(e['sessions']) if isinstance(e['sessions'], str) else e['sessions']
        if sessions:
            starts = [x['start_date'] for x in sessions]
            ends = [x.get('end_date') or x['start_date'] for x in sessions]
            first, last = min(starts), max(ends)
        else:
            first, last = e['activity_start'], e['activity_end'] or e['activity_start']
        bind.execute(sa.text('UPDATE user_events SET start_date=:s, end_date=:e WHERE id=:id'), dict(s=first, e=last if last != first else None, id=e['id']))
        bind.execute(sa.text('INSERT INTO user_events (user_id, post_id, activity_id, title, start_date, end_date, start_time, end_time, memo, created_at) '
                             'VALUES (:u, :p, :a, :t, :s, :e, :st, :et, :m, :c)'),
                     dict(u=e['user_id'], p=e['post_id'], a=new_act if new_act and not in_place else None, t=title, s=span['start_date'],
                          e=span['end_date'], st=span['start_time'], et=span['end_time'], m=e['memo'], c=e['created_at']))

    # 3. 컬럼 삭제. 테이블을 새로 만들어 옮기는 방식(recreate)은 FK(ON DELETE CASCADE/SET NULL) 때문에 세부 일정·담은 일정 연결이 지워지므로,
    #    SQLite 의 ALTER TABLE DROP COLUMN 을 직접 쓴다(recreate='never').
    with op.batch_alter_table('post_activities', recreate='never') as b:
        for col in ('apply_start', 'apply_end', 'apply_start_time', 'apply_end_time'):
            b.drop_column(col)
    with op.batch_alter_table('user_events', recreate='never') as b:
        for col in ('apply_start', 'apply_end', 'apply_start_time', 'apply_end_time', 'activity_start', 'activity_end'):
            b.drop_column(col)


def downgrade() -> None:
    with op.batch_alter_table('post_activities') as b:
        b.add_column(sa.Column('apply_start', sa.Date(), nullable=True))
        b.add_column(sa.Column('apply_end', sa.Date(), nullable=True))
        b.add_column(sa.Column('apply_start_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('apply_end_time', sa.String(length=5), nullable=True))
    with op.batch_alter_table('user_events') as b:
        b.add_column(sa.Column('apply_start', sa.Date(), nullable=True))
        b.add_column(sa.Column('apply_end', sa.Date(), nullable=True))
        b.add_column(sa.Column('apply_start_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('apply_end_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('activity_start', sa.Date(), nullable=True))
        b.add_column(sa.Column('activity_end', sa.Date(), nullable=True))
