"""개방(open) 소식 종류 추가: 기존 '개방' 활동의 alert_kind 를 event 에서 open 으로

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-16 12:00:00.000000

alert_kind 는 문자열 컬럼이라 스키마는 그대로다. 예전에 event 로 분류됐거나 소식 표시가 없던 '24시간 개방'·'통금 해제' 활동(시험기간의 한시적 개방)을 open 으로 바꾼다. 새 공간 개방 안내 같은 것은 바꾸지 않는다.
(새 분석부터는 프롬프트가 open 으로 분류한다.) downgrade 는 open 을 event 로 되돌린다.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0008'
down_revision: Union[str, Sequence[str], None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

WHERE = "((title LIKE '%24시간%' AND title LIKE '%개방%') OR title LIKE '%통금 해제%') AND (alert_kind IS NULL OR alert_kind = 'event')"


def upgrade() -> None:
    bind = op.get_bind()
    for table in ('post_activities', 'user_events'):
        bind.execute(sa.text(f"UPDATE {table} SET alert_kind = 'open' WHERE {WHERE}"))


def downgrade() -> None:
    bind = op.get_bind()
    for table in ('post_activities', 'user_events'):
        bind.execute(sa.text(f"UPDATE {table} SET alert_kind = 'event' WHERE alert_kind = 'open'"))
