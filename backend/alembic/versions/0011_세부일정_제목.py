"""세부 일정 제목(post_activity_sessions.label): 차수·줄마다 다른 이름

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-17 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0011'
down_revision: Union[str, Sequence[str], None] = '0010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('post_activity_sessions', sa.Column('label', sa.String(length=100), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('post_activity_sessions', recreate='never') as batch:
        batch.drop_column('label')
