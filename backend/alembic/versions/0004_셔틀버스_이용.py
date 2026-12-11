"""프로필에 셔틀버스 이용(shuttle_user) 추가

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-12 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('user_profiles') as b:
        b.add_column(sa.Column('shuttle_user', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table('user_profiles') as b:
        b.drop_column('shuttle_user')
