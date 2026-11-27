"""alembic 환경. DB 주소는 .env의 DATABASE_URL을 따른다. 모델 변경 후: uv run alembic revision --autogenerate -m "설명" """
from alembic import context

from suriefing.shared import models  # noqa: F401  (테이블 등록)
from suriefing.shared.config import settings
from suriefing.shared.database import Base, engine

config = context.config
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        # SQLite는 ALTER가 제한적이라 batch 모드로 테이블을 재생성한다
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
