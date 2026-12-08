# Suriefing API 이미지. .env 와 data/ 는 넣지 않는다 (실행 시 compose 가 주입/마운트).
FROM python:3.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.8.0 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app

# 의존성 레이어 (pyproject/uv.lock 이 바뀔 때만 다시 빌드)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY alembic ./alembic
COPY suriefing ./suriefing
RUN uv sync --frozen --no-dev

EXPOSE 8000
CMD ["uvicorn", "suriefing.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
