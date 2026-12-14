"""FastAPI 앱 진입점: uv run uvicorn suriefing.api.main:app --host 0.0.0.0 --port 8000"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from suriefing.api.routers import (auth, buildings, cafeteria, campus, channels, health, home, internal_academic, internal_meals,
                                   internal_ops, internal_posts, my_events, posts, push, schedule, users)
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger

logger = getLogger(__name__)

@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.internal_api_key == 'change-me' or settings.jwt_secret == 'change-me-too':
        logger.warning('INTERNAL_API_KEY / JWT_SECRET 이 기본값입니다. .env에서 반드시 바꾸세요.')
    logger.info('%s 시작 (DB=%s, AI=%s, 푸시=%s)', settings.app_name, settings.database_url.split('///')[0],
                settings.ai_provider, '켜짐' if settings.vapid_private_key else '꺼짐(VAPID 키 없음)')
    yield


app = FastAPI(lifespan=lifespan, title=settings.app_name, version='0.1.0', root_path=settings.root_path,
              description='수원대 통합 공지 브리핑 서비스 API. 크롤러 입력용 /internal/* 은 X-API-Key 헤더가 필요합니다.')

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                   allow_methods=['*'], allow_headers=['*'])

ROUTERS = (health, auth, users, channels, posts, home, schedule, my_events, cafeteria, buildings, campus, push,
           internal_posts, internal_meals, internal_academic, internal_ops)
for r in ROUTERS:
    app.include_router(r.router)
