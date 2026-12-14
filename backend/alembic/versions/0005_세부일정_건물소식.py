"""활동 세부 일정(건물별 단수 등) + 신청 시각 + 건물 소식 종류

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-14 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('post_activities') as b:
        b.add_column(sa.Column('apply_start_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('apply_end_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('alert_kind', sa.String(length=20), nullable=True))
    op.create_table('post_activity_sessions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('activity_id', sa.Integer(), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('start_time', sa.String(length=5), nullable=True),
    sa.Column('end_time', sa.String(length=5), nullable=True),
    sa.Column('location', sa.String(length=200), nullable=True),
    sa.Column('campus_wide', sa.Boolean(), nullable=False, server_default=sa.false()),
    sa.ForeignKeyConstraint(['activity_id'], ['post_activities.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_post_activity_sessions_activity_id', 'post_activity_sessions', ['activity_id'])
    op.create_table('session_buildings',
    sa.Column('session_id', sa.Integer(), nullable=False),
    sa.Column('building_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['building_id'], ['buildings.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['session_id'], ['post_activity_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id', 'building_id')
    )
    with op.batch_alter_table('user_events') as b:
        b.add_column(sa.Column('apply_start_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('apply_end_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('alert_kind', sa.String(length=20), nullable=True))
        b.add_column(sa.Column('sessions', sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('user_events') as b:
        for c in ('sessions', 'alert_kind', 'apply_end_time', 'apply_start_time'):
            b.drop_column(c)
    op.drop_table('session_buildings')
    op.drop_index('ix_post_activity_sessions_activity_id', table_name='post_activity_sessions')
    op.drop_table('post_activity_sessions')
    with op.batch_alter_table('post_activities') as b:
        for c in ('alert_kind', 'apply_end_time', 'apply_start_time'):
            b.drop_column(c)
