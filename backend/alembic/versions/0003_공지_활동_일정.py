"""공지 활동(post_activities) + 일정에 활동 연결

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-11 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('post_activities',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('apply_start', sa.Date(), nullable=True),
    sa.Column('apply_end', sa.Date(), nullable=True),
    sa.Column('start_date', sa.Date(), nullable=True),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('start_time', sa.String(length=5), nullable=True),
    sa.Column('end_time', sa.String(length=5), nullable=True),
    sa.Column('location', sa.String(length=100), nullable=True),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_post_activities_post_id', 'post_activities', ['post_id'])
    with op.batch_alter_table('user_events') as b:
        b.drop_constraint('uq_user_event_post', type_='unique')
        b.add_column(sa.Column('activity_id', sa.Integer(), nullable=True))
        b.add_column(sa.Column('apply_start', sa.Date(), nullable=True))
        b.add_column(sa.Column('apply_end', sa.Date(), nullable=True))
        b.add_column(sa.Column('activity_start', sa.Date(), nullable=True))
        b.add_column(sa.Column('activity_end', sa.Date(), nullable=True))
        b.add_column(sa.Column('start_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('end_time', sa.String(length=5), nullable=True))
        b.add_column(sa.Column('location', sa.String(length=100), nullable=True))
        b.create_foreign_key('fk_user_events_activity', 'post_activities', ['activity_id'], ['id'], ondelete='SET NULL')
        b.create_unique_constraint('uq_user_event_activity', ['user_id', 'activity_id'])


def downgrade() -> None:
    with op.batch_alter_table('user_events') as b:
        b.drop_constraint('uq_user_event_activity', type_='unique')
        b.drop_constraint('fk_user_events_activity', type_='foreignkey')
        for c in ('location', 'end_time', 'start_time', 'activity_end', 'activity_start', 'apply_end', 'apply_start', 'activity_id'):
            b.drop_column(c)
        b.create_unique_constraint('uq_user_event_post', ['user_id', 'post_id'])
    op.drop_index('ix_post_activities_post_id', table_name='post_activities')
    op.drop_table('post_activities')
