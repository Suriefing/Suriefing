"""대표 활동(post_activities.is_primary): 공지의 마감일은 대표 활동의 끝나는 날

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-16 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0010'
down_revision: Union[str, Sequence[str], None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

APPLY_WORDS = ('신청', '접수', '제출', '등록', '지원')


def upgrade() -> None:
    op.add_column('post_activities', sa.Column('is_primary', sa.Boolean(), nullable=False, server_default=sa.false()))
    # 기존 공지: 마감일(posts.deadline)과 끝나는 날(없으면 시작일)이 같은 활동을 대표로 표시한다.
    # 같은 날이 여럿이면 제목에 신청·접수·제출·등록·지원이 있는 활동을 우선하고, 그다음은 앞선 활동. 맞는 활동이 없으면 마감일을 그대로 둔다.
    bind = op.get_bind()
    acts = sa.table('post_activities', sa.column('id', sa.Integer), sa.column('post_id', sa.Integer), sa.column('title', sa.String),
                    sa.column('start_date', sa.Date), sa.column('end_date', sa.Date), sa.column('sort_order', sa.Integer),
                    sa.column('is_primary', sa.Boolean))
    posts = sa.table('posts', sa.column('id', sa.Integer), sa.column('deadline', sa.Date))
    by_post: dict[int, list] = {}
    rows = bind.execute(sa.select(acts.c.id, acts.c.post_id, acts.c.title, acts.c.start_date, acts.c.end_date, posts.c.deadline)
                        .select_from(acts.join(posts, posts.c.id == acts.c.post_id))
                        .where(posts.c.deadline.is_not(None)).order_by(acts.c.post_id, acts.c.sort_order, acts.c.id)).all()
    for r in rows:
        if (r.end_date or r.start_date) == r.deadline:
            by_post.setdefault(r.post_id, []).append(r)
    for cands in by_post.values():
        pick = next((c for c in cands if any(w in c.title for w in APPLY_WORDS)), cands[0])
        bind.execute(acts.update().where(acts.c.id == pick.id).values(is_primary=True))


def downgrade() -> None:
    with op.batch_alter_table('post_activities', recreate='never') as batch:
        batch.drop_column('is_primary')
