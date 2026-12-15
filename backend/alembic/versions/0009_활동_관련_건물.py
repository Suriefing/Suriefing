"""활동 ↔ 건물(activity_buildings): AI 가 활동마다 뽑은 관련 건물

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-16 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0009'
down_revision: Union[str, Sequence[str], None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('activity_buildings',
    sa.Column('activity_id', sa.Integer(), nullable=False),
    sa.Column('building_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['activity_id'], ['post_activities.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['building_id'], ['buildings.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('activity_id', 'building_id')
    )


def downgrade() -> None:
    op.drop_table('activity_buildings')
