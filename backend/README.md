# Suriefing API

수원대 통합 공지 브리핑 서비스의 백엔드. 흩어진 공지(통합·장학/대출·취업·대학원·기숙사·도서관·DS&ML센터)와 학식·학사일정을 수집하고,
AI로 분류·요약·중요도·마감일을 뽑아, 내 일정/푸시 알림으로 이어주는 **FastAPI + SQLite** 서버와 **크롤러**.

| 문서 | 내용 |
|---|---|
| [docs/01_기능정의서.md](docs/01_기능정의서.md) | 화면별 기능, 개인화/알림 규칙, 크롤러·AI, **임의로 정한 사항** |
| [docs/02_DB설계.md](docs/02_DB설계.md) | ER 다이어그램, 테이블 정의 |
| [docs/03_API명세.md](docs/03_API명세.md) | 엔드포인트 표(자동 생성), 요청/응답 예시, 푸시 구독 흐름 |

## 빠른 시작

```bash
uv sync                                  # 의존성 설치
cp .env.example .env                     # 설정 (최소: INTERNAL_API_KEY, JWT_SECRET 변경)
uv run alembic upgrade head              # DB 생성/마이그레이션
uv run python -m suriefing.shared.seed   # 채널·건물 초기 데이터
uv run uvicorn suriefing.api.main:app --host 0.0.0.0 --port 8000   # API  → http://localhost:8000/docs
uv run python -m suriefing.crawler       # 크롤러 (API가 켜져 있어야 함)
uv run pytest                            # 테스트
```
카카오 키가 아직 없으면 `.env`에 `DEV_LOGIN_ENABLED=true` 후 `POST /auth/dev-login` 으로 토큰을 받아 프론트를 개발할 수 있다(운영에서는 끌 것).

## 구조

```
suriefing/
├─ shared/                 API·크롤러 공통
│  ├─ config.py            .env 설정 (모든 키/URL/정책값)
│  ├─ logger.py            로거 (suriefing.getLogger)
│  ├─ database.py          엔진/세션 (SQLite WAL, FK 강제)
│  ├─ models.py            테이블 정의
│  ├─ enums.py, time_utils.py
│  ├─ schemas/ingest.py    크롤러 → API 입력 규격(양쪽이 같은 모델 사용)
│  └─ seed/                채널·건물 초기 데이터 (`python -m suriefing.shared.seed`)
├─ api/
│  ├─ main.py              앱 조립, CORS
│  ├─ deps.py, security.py 인증 의존성, JWT
│  ├─ routers/             엔드포인트 (파일 하나 = 기능 하나: posts, home, schedule, my_events, cafeteria, buildings, users, push, auth, internal_*)
│  ├─ schemas/             응답/요청 모델
│  ├─ services/            비즈니스 로직 (relevance, post_query, notifier, push_sender, kakao ...)
│  └─ tools/               VAPID 키 생성, API 문서 생성
└─ crawler/
   ├─ __main__.py          실행 진입점 (`--only`, `--reminders`)
   ├─ pipeline.py          목록 → 신규 판별 → 본문 → AI 분석 → API 저장
   ├─ api_client.py, http.py, text.py, base.py
   ├─ sources/             사이트별 크롤러 (교체/추가 단위)
   │  ├─ notice.py (통합·장학·취업·대학원)  dorm.py  dsml.py  library.py
   │  ├─ cafeteria.py  academic_calendar.py
   │  └─ cms_board.py      수원대 CMS 게시판 공통 파서, __init__.py = 소스 등록부
   └─ ai/                  분석기 (claude = Haiku 5.5(프롬프트 캐시 선택), heuristic = 대체용, factory.py 가 선택)
alembic/                   마이그레이션
tests/
.github/workflows/crawler.yml   self-hosted runner 에서 30분마다 크롤링
```

## 설정 (.env)
모든 키와 정책값은 `.env` 로 바꾼다. 항목 설명은 [.env.example](.env.example). 주요 항목:

| 목적 | 변수 |
|---|---|
| 카카오 로그인 | `KAKAO_CLIENT_ID`, `KAKAO_CLIENT_SECRET`, `KAKAO_REDIRECT_URI` (카카오 콘솔 Redirect URI와 동일), `CLIENT_URL` |
| 크롤러 ↔ API | `INTERNAL_API_KEY`, `API_BASE_URL` |
| AI 분석 | `AI_PROVIDER=claude\|heuristic`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `AI_PROMPT_CACHE`(프롬프트 캐시 on/off) |
| 웹 푸시 | `uv run python -m suriefing.api.tools.vapid` 로 키 생성 → `VAPID_*` |
| 크롤링 대상 | `CRAWLER_SOURCES` (쉼표 구분) |

## 크롤러 / AI
- **사이트 구조가 바뀌면** 해당 `crawler/sources/*.py` 하나만 고친다. 새 사이트는 `PostSource`/`DataSource` 를 상속한 파일을 만들고 `sources/__init__.py` 의 `REGISTRY` 에 등록, 공지 채널이면 `shared/seed/channels.py` 에도 추가 후 시드를 다시 실행.
- **AI 분석**: 기본은 Claude Haiku 5.5(`ANTHROPIC_API_KEY` 필요). 응답 형식은 structured output(JSON 스키마)으로 강제하고, 시스템 프롬프트 캐시는 기본 꺼짐(`AI_PROMPT_CACHE=true` 로 켬. 프롬프트가 최소 캐시 길이 512토큰보다 짧으면 켜도 적용되지 않음). 키가 없거나 호출이 실패하면 규칙 기반(heuristic)으로 자동 대체되어 크롤링이 멈추지 않는다. LLM 없이 돌리려면 `AI_PROVIDER=heuristic`.
- 일부만 실행: `uv run python -m suriefing.crawler --only dorm,library`

## 운영 (노트북 서버 + self-hosted runner)
1. API: `uv run uvicorn suriefing.api.main:app --host 0.0.0.0 --port 8000` (프로세스 유지는 tmux/systemd 등).
2. 러너: 같은 PC에 GitHub self-hosted runner 설치(+ `uv`). 저장소 Secrets/Variables 에 `.env` 와 같은 이름으로 `API_BASE_URL`(예: `http://localhost:8000`), `INTERNAL_API_KEY`, `AI_PROVIDER`, 필요한 AI 키 등록 → `.github/workflows/crawler.yml` 이 30분마다 크롤링, 매일 08:00(KST)에는 일정 D-n 알림까지 실행.
3. 로그: 콘솔 출력. 파일로 남기려면 `uv run uvicorn ... >> api.log 2>&1`. 크롤 결과 이력은 `crawl_runs` 테이블.
4. 프론트(Vercel, HTTPS)에서 호출하려면 API도 HTTPS로 노출해야 하고(브라우저 mixed-content 차단, 푸시도 HTTPS 필요), `CORS_ORIGINS` 에 프론트 주소를 넣는다.

## 알려진 한계
- 수원대 게시판이 2페이지 이후를 지원하지 않아 소스당 최근 1페이지(10~30건)만 수집.
- 카카오 실로그인, 실제 브라우저 푸시 수신, Claude 실호출은 키·기기가 없어 **자동 테스트와 mock으로만 검증**(크롤링·API·heuristic 분석은 실제 사이트로 검증).
- 건물 31개/좌표는 임시 데이터(`shared/seed/buildings.py`).
