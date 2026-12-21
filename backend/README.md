# Suriefing API

수원대 통합 공지 브리핑 서비스의 백엔드. 흩어진 공지(통합·장학/대출·취업·대학원·기숙사·도서관·DS&ML센터)와 학식·학사일정을 수집하고,
AI로 분류·요약·중요도·대상·일정(신청 기간·발표·행사 등)을 뽑아, 내 일정·캠퍼스맵 건물 소식·푸시 알림으로 이어주는 **FastAPI + SQLite** 서버와 **크롤러**.

| 문서 | 내용 |
|---|---|
| [docs/01_기능정의서.md](docs/01_기능정의서.md) | 화면별 기능, 개인화/알림 규칙, 크롤러·AI, **임의로 정한 사항** |
| [docs/02_DB설계.md](docs/02_DB설계.md) | ER 다이어그램, 테이블 정의 |
| [docs/03_API명세.md](docs/03_API명세.md) | 엔드포인트 표, 요청/응답 예시, 푸시 구독 흐름. 표 아래 설명은 손으로 쓴 것이라 `api/tools/gen_api_doc` 로 전체를 다시 생성하면 사라진다(표만 갱신할 것) |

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
│  ├─ manual_data.py       사람이 직접 관리하는 데이터: 캠퍼스맵 수동 소식(공사 등), 기간별 학식 운영 변경
│  ├─ schemas/ingest.py    크롤러 → API 입력 규격(양쪽이 같은 모델 사용)
│  └─ seed/                채널·건물 초기 데이터 (`python -m suriefing.shared.seed`)
├─ api/
│  ├─ main.py              앱 조립, CORS
│  ├─ deps.py, security.py 인증 의존성, JWT
│  ├─ routers/             엔드포인트 (파일 하나 = 기능 하나: posts, home, schedule, my_events, cafeteria, buildings, campus, users, push, auth, internal_*)
│  ├─ schemas/             응답/요청 모델
│  ├─ services/            비즈니스 로직 (relevance, post_query, notifier, building_service, building_linker, cafeteria, push_sender, kakao ...)
│  └─ tools/               VAPID 키 생성, API 문서 생성
└─ crawler/
   ├─ __main__.py          실행 진입점 (`--only`, `--limit`, `--reminders`). 크롤링 뒤 새 공지·팔로우 건물 소식 알림을 한 번 요청
   ├─ pipeline.py          목록 → 신규 판별 → 본문 → AI 분석 → API 저장
   ├─ api_client.py, http.py, text.py, base.py
   ├─ sources/             사이트별 크롤러 (교체/추가 단위)
   │  ├─ notice.py (통합·장학·취업·대학원)  dorm.py  dsml.py  library.py
   │  ├─ cafeteria.py  academic_calendar.py
   │  └─ cms_board.py      수원대 CMS 게시판 공통 파서, __init__.py = 소스 등록부
   ├─ backfill/            과거 공지 일괄 수집(최초 1회): scan → submit(배치+캐시) → apply
   └─ ai/                  분석기 (claude = Haiku 5.5(프롬프트 캐시 선택), heuristic = 대체용, factory.py 가 선택)
alembic/                   마이그레이션
tests/
.github/workflows/ (저장소 루트)    crawler.yml 수동 실행 전용(cronjob.org 가 호출, crawler 러너)
                                   deploy-api.yml main 의 backend/ 변경 push → 테스트·이미지 빌드·노트북 배포
Dockerfile, compose.yml, deploy/   API 이미지, api+tunnel(공식 이미지) 구성, 배포 스크립트
```

## 설정 (.env)
모든 키와 정책값은 `.env` 로 바꾼다. 항목 설명은 [.env.example](.env.example). 주요 항목:

| 목적 | 변수 |
|---|---|
| 카카오 로그인 | `KAKAO_CLIENT_ID`, `KAKAO_CLIENT_SECRET`, `KAKAO_REDIRECT_URI` (카카오 콘솔 Redirect URI와 동일), `CLIENT_URL` |
| 크롤러 ↔ API | `INTERNAL_API_KEY`, `API_BASE_URL` |
| AI 분석 | `AI_PROVIDER=claude\|heuristic`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `AI_PROMPT_CACHE`(프롬프트 캐시 on/off), `AI_USE_IMAGES`·`AI_MAX_IMAGES`(본문 이미지 분석 on/off·공지당 최대 장수, 0=제한 없음)·`AI_IMAGE_MIN_BYTES` |
| 웹 푸시 | `uv run python -m suriefing.api.tools.vapid` 로 키 생성 → `VAPID_*` |
| 크롤링 대상 | `CRAWLER_SOURCES` (쉼표 구분), `CRAWLER_MAX_AGE_DAYS`(정기 크롤링에서 이보다 오래된 글은 저장 안 함, 기본 180) |
| 알림 | `PUSH_MIN_IMPORTANCE`(이 중요도 이상은 대상 모두에게), `PUSH_MAX_AGE_HOURS`(오래된 글은 알림 안 함), `REMINDER_DAYS`(담은 일정 D-n, 기본 `3,1,0`) |

## 크롤러 / AI
- **사이트 구조가 바뀌면** 해당 `crawler/sources/*.py` 하나만 고친다. 새 사이트는 `PostSource`/`DataSource` 를 상속한 파일을 만들고 `sources/__init__.py` 의 `REGISTRY` 에 등록, 공지 채널이면 `shared/seed/channels.py` 에도 추가 후 시드를 다시 실행.
- **AI 분석**: 기본은 Claude Haiku 5.5(`ANTHROPIC_API_KEY` 필요). 응답 형식은 structured output(JSON 스키마)으로 강제하고, 시스템 프롬프트 캐시는 기본 꺼짐(`AI_PROMPT_CACHE=true` 로 켬. 프롬프트가 최소 캐시 길이 512토큰보다 짧으면 켜도 적용되지 않음). 키가 없거나 호출이 실패하면 규칙 기반(heuristic)으로 자동 대체되어 크롤링이 멈추지 않는다. LLM 없이 돌리려면 `AI_PROVIDER=heuristic`.
- 일부만 실행: `uv run python -m suriefing.crawler --only dorm,library`
- **중복 공지**: 같은 글이 여러 게시판에 올라오면(제목·게시일 같음, 공백·기호 표기 차이는 무시, 작성자가 같거나 한쪽이 통합공지면 작성자는 보지 않음) 구체적인 게시판 글 하나만 남긴다(통합공지 글은 대체). 이미 저장된 중복은 `POST /internal/posts/dedupe?apply=true` 로 정리(먼저 `apply=false` 로 대상 확인).
- **AI가 뽑는 것**: 분류·중요도·한 줄 요약·대표 활동(→마감일)·대상(소속·학적·학년·전공·기숙사·유학생·셔틀)·활동. 프롬프트는 `crawler/ai/prompt.py`, 결과 정리는 `crawler/ai/parsing.py`. 프롬프트를 고친 뒤에는 결과가 글마다 조금씩 달라질 수 있으니 문제 공지로 실제 분석을 돌려 확인한다.
- **대표 활동과 마감일**: 한 가지 일을 신청 → 발표 → 납부로 나눈 공지에서만 AI가 신청 활동 하나를 `is_primary`로 고르고, 그 끝나는 날이 공지 마감일이다(AI는 마감일을 따로 내지 않음). 공지의 '일정 추가'는 이 활동을 담는다. 관련 없는 항목을 나열한 공지는 대표 활동도 마감일도 없다.
- **활동 = 일정 하나**: 신청 기간, 합격자 발표, 행사 일시, 납부 기간은 각각 별도의 활동(`start_date`~`end_date`, `start_time`/`end_time`)이다. 마감일만 있으면 `start_date` 없이 `end_date`·`end_time` 만 저장하고, 일정에 담을 때 마감일·마감 시각이 일정의 시작일·시작 시각이 된다. 같은 일의 여러 회차·건물별 일정은 `sessions`(세부 일정)에 담는다. 정전·단수·인터넷·공사·행사는 `alert_kind` 로 표시되어 캠퍼스맵 건물 소식이 된다.

## 알림 (웹 푸시)
크롤러가 모든 소스를 돌린 뒤 `POST /internal/notify/new-posts` 를 한 번 호출하고, `--reminders` 를 붙이면 `POST /internal/reminders/run` 도 호출한다.
- **새 공지**: 대상에 해당하고 (중요도 `PUSH_MIN_IMPORTANCE` 이상이거나 팔로우한 건물의 글인) 사용자에게, 게시 48시간 안의 글만. 사용자별로 글이 1건이면 `[필수] 제목`+요약, 2건 이상이면 `n개의 공지가 새로 등록됐어요` 한 통.
- **팔로우한 건물 소식**: 내가 팔로우한 건물의 정전·단수·인터넷 장애·공사가 진행 중이거나 7일 안에 시작하면 한 번 알린다(여러 건이면 한 통). 이 소식을 일정에 담았다면 D-n 알림은 보내지 않는다.
- **내 일정 D-n**: `[D-3] 일정명`, 당일은 `[D-Day]`. 기간 일정은 시작일과 끝나는 날에 각각.
- 알림마다 `tag` 가 달라 기기에서 서로 대체되지 않고 쌓인다. 알림을 끈 사용자(`notify_enabled=false`)에게는 가지 않고, 같은 알림은 `notification_logs` 로 한 번만 보낸다.

## 수동 관리 데이터 (`suriefing/shared/manual_data.py`)
AI·크롤러가 알 수 없는 사정은 코드를 건드리지 않고 이 파일의 목록만 고친 뒤 배포한다.
- `MANUAL_ALERTS`: 캠퍼스맵 건물 소식(공사 등). 종료일이 없으면 항목을 고칠 때까지 "진행 중"으로 표시.
- `CAFETERIA_OVERRIDES`: 기간별 학식 운영 변경(휴무, 운영 시간 변경). 그 기간의 식단 응답에 안내가 붙는다.

## 과거 공지 일괄 수집 (backfill, 최초 1회)
평소 크롤러는 목록 1쪽(최근 글)만 보므로, 지난 글은 `suriefing.crawler.backfill` 로 한 번에 채운다. 사이트의 목록을 쪽별로 넘기며 기간 내 공지를 모으고, 운영 DB 에 **없는 글만** AI 로 분석해 넣는다(이미 있는 글은 `--include-existing` 을 줄 때만 덮어쓴다).

**작동 방식** — 3단계, 단계마다 `data/backfill/state.json` 에 저장되어 끊겨도 같은 명령으로 이어진다.
1. `scan`: 7개 채널 목록을 1쪽부터 넘긴다(고정 공지는 모든 쪽에 반복되므로 중복 제거, 기간보다 오래된 쪽이 나오면 중단). 운영 API 에 물어 신규 글만 골라 본문을 수집한다.
2. `submit`: 신규 글을 **Message Batches**(50% 할인)로 제출한다. 시스템 프롬프트에 **1시간 캐시**를 걸어 공통 부분 비용을 더 줄인다. 요청 내용은 기존 분석기와 같다(Claude Haiku 5.5, 구조화 응답, effort low). 처리에는 보통 1시간 안, 최대 24시간이 걸린다.
3. `apply`: 끝난 배치의 결과를 받아 오래된 글부터 운영 DB 에 저장한다(진행 상황 `[n/전체]`와 남은 시간을 20건마다 출력). 저장 직전에 한 번 더 확인해 그 사이 들어온 글은 건너뛴다. 분석에 실패한 글은 `failed` 로 남고 `submit` 을 다시 하면 그 글만 재제출된다.

새 공지 푸시는 게시 48시간이 지난 글에는 나가지 않으므로(`PUSH_MAX_AGE_HOURS`) 과거 글을 넣어도 알림이 가지 않는다.

**사용법** (`.env` 에 `API_BASE_URL`=운영 주소, `INTERNAL_API_KEY`=운영 키, `ANTHROPIC_API_KEY` 필요)
```bash
# 0) 확인: 기간 내 글이 끝까지 잡히는지, 신규가 몇 건인지 (본문·AI·저장 없음, 무료)
uv run python -m suriefing.crawler.backfill scan --list-only

# 1) 시험: 채널마다 2건만 본문 수집 → 5건만 배치 제출 → 끝나면 저장 (비용 1원 미만)
uv run python -m suriefing.crawler.backfill scan --limit 2
uv run python -m suriefing.crawler.backfill submit --dry-run      # 대상만 확인
uv run python -m suriefing.crawler.backfill submit --limit 5
uv run python -m suriefing.crawler.backfill apply --wait

# 2) 전체: 같은 명령을 옵션 없이 (이미 수집·제출한 글은 건너뜀)
uv run python -m suriefing.crawler.backfill scan
uv run python -m suriefing.crawler.backfill submit
uv run python -m suriefing.crawler.backfill apply --wait          # 끝날 때까지 60초마다 확인, Ctrl+C 후 나중에 다시 실행해도 됨
```
- `scan` 옵션: `--only notice_main,dorm` 채널 선택, `--since 2026-01-01`(기본) / `--until`, `--max-pages`(채널당 안전장치, 기본 300, 부족하면 표에 "아니오"가 뜨고 종료 코드 1), `--limit N` 채널당 N건만.
- `submit --no-batch [--workers 4]`: 배치를 쓰지 않고 **바로 분석**한다(요금은 배치의 2배, 1,000건 기준 약 $0.4~0.6 vs $0.2~0.3). 24시간 대기 없이 끝나며, 끝나면 `apply` 만 실행하면 된다(`--wait` 불필요). 요청 내용·1시간 캐시는 배치와 같고, 한 건이 실패해도 계속하며 실패한 글은 `submit --no-batch` 를 다시 하면 재시도된다.
- `apply --workers N`: 저장이 느릴 때(운영 API 왕복이 글당 1초 안팎이라 900건이면 15~20분) **이미 있는 글을 덮어쓰는 글**을 N개씩 동시에 보낸다(기본 1=차례로, 권장 4). 새로 만드는 글은 id 를 시간순으로 맞추고 중복 정리 규칙이 경합하지 않도록 항상 차례로 저장한다. 재분석(`reanalyze`) 후 저장에 쓴다: `uv run python -m suriefing.crawler.backfill apply --workers 4`
- `status`: 배치 진행 상황과 토큰·캐시 적중률 확인. `--state 경로` 로 상태 파일을 바꿀 수 있다(시험용 분리).
- **이미 있는 글까지 전부 다시 분석해 덮어쓰기** (새 분석 항목을 과거 글에도 채울 때):
  ```bash
  uv run python -m suriefing.crawler.backfill scan --include-existing
  uv run python -m suriefing.crawler.backfill submit
  uv run python -m suriefing.crawler.backfill apply --wait
  ```
- `scan --include-existing`: 운영 DB 에 **이미 있는 글도** 다시 분석해 덮어쓴다(제목·본문·AI 분석·활동 갱신, `id`·게시일·읽음/담은 일정은 유지, 푸시 알림 없음). 프롬프트를 개선했거나 새 분석 항목이 생겼을 때 과거 글에도 반영하려고 쓴다. 이미 `saved` 인 글을 다시 분석하려면 `state.json` 의 글 상태를 `collected` 로, `overwrite` 를 `true` 로 되돌려도 된다. 이 옵션으로 수집한 글은 `apply` 에서 "이미 있음" 확인 없이 저장된다. 전체를 돌리면 이 옵션을 쓴 `scan` 한 번 → `submit` → `apply --wait`. 비용은 전체 글 수(약 900건)에 비례한다.
- `scan --only-missing`: 운영 DB 에는 **있지만 로컬 `state.json` 에는 없는 글만** 본문을 수집한다(덮어쓰기로 분석). 전체 재수집(`--include-existing`)이 오래 걸릴 때, 예를 들어 백필 이후 매일 크롤러가 넣은 글이나 상태 파일을 잃어버린 글을 채운다. 목록 쪽은 그대로 훑지만(본문보다 훨씬 가볍다) 본문은 상태 파일에 없는 글만 받는다. 새 글(운영 DB 에도 없는 글)은 대상이 아니고(그건 옵션 없는 `scan`), 이미 상태 파일에 있는 글은 건너뛰므로 그 글은 `reanalyze` 로 분석만 다시 한다. 전체를 새 프롬프트로 돌릴 때: `scan --only-missing` → `reanalyze` → `submit` → `apply`. `--include-existing` 과는 함께 쓸 수 없다.
- **수집은 건너뛰고 분석만 다시** (프롬프트를 고친 뒤 등): `reanalyze` 가 `state.json` 에 저장된 본문은 그대로 두고 글 상태만 분석 대기로 되돌린다. 이어서 `submit` → `apply`.
  ```bash
  uv run python -m suriefing.crawler.backfill reanalyze                 # 전체 (--only dorm,library 채널 선택, --limit 5 최신 5건만)
  uv run python -m suriefing.crawler.backfill submit --no-batch --workers 4
  uv run python -m suriefing.crawler.backfill apply --workers 4        # 덮어쓰기 저장은 4건씩 동시에
  ```
- 처음부터 다시 하려면 `data/backfill/state.json` 을 지운다(운영 DB 에 저장된 글은 `scan` 이 "이미 있음"으로 건너뛴다).
- AI 응답이 길어 잘리면(출력 한도 `max_tokens`) 그 글은 `failed` 로 남는다. 한도는 8192 로 올려 두었고, `submit` 을 다시 하면 실패한 글만 재제출된다.
- 학교 서버 부하를 줄이려고 요청마다 `CRAWLER_REQUEST_DELAY`(0.1초)를 둔다. 2026년 전체 목록 훑기만 약 4분, 본문 수집은 글당 약 1초.

## 운영 (노트북 + Docker + Cloudflare Tunnel, 크롤러는 cronjob.org)
- **배포**: `main` 에 push(`backend/` 가 바뀐 경우, 문서만 바뀐 경우 제외, 수동 실행도 가능) → 저장소 루트 `.github/workflows/deploy-api.yml` 이 **테스트 → API 이미지만 빌드해 GHCR push → 노트북의 `api` 러너가 `docker compose` 로 배포**. 터널은 공식 `cloudflare/cloudflared` 이미지를 그대로 쓴다(빌드 없음). 배포 전 DB 백업, `/health` 실패 시 이전 태그로 롤백.
- **크롤러**: `crawler.yml` 은 수동 실행(workflow_dispatch) 전용. 외부 **cronjob.org** 가 GitHub API 로 호출하고, 노트북의 `crawler` 러너에서 돈다.
- **설정**: Secret **`ENV_FILE` 하나**에 `.env` 파일 내용 전체. API·크롤러·터널이 모두 이것만 쓴다.
- **DB**: 노트북의 `DEPLOY_DIR/data/suriefing.db`(기본 `~/suriefing/data`)에 저장된다. 컨테이너를 지우고 다시 만들어도, 이미지를 바꿔도 남는다(호스트 폴더 마운트). `~/suriefing/data` 는 러너 작업 폴더(`runners/*/_work`) 바깥이라 체크아웃 정리에 영향받지 않는다. `docker compose down -v` 와 `rm -rf ~/suriefing/data`, `~/suriefing` 통째 삭제만 조심한다.

### 폴더 구성: 전부 `~/suriefing` 안에
```
~/suriefing/
├─ .env, tunnel.env        배포 때마다 Secret ENV_FILE 에서 생성 (API용 / 터널용)
├─ data/suriefing.db       DB (재배포해도 유지)
├─ backups/                배포 전 DB 백업 (최근 14개)
└─ runners/
   ├─ api/                 배포용 러너 (라벨 api)      작업 폴더: runners/api/_work
   └─ crawler/             크롤러용 러너 (라벨 crawler)  작업 폴더: runners/crawler/_work
```
- 러너의 작업 폴더(`runners/*/_work`)는 체크아웃마다 정리되지만, DB·설정은 그 바깥인 `~/suriefing/data` 등에 있어서 영향이 없다. `~/suriefing/runners` 를 통째로 지우지 않는 한 안전하다.
- `deploy.sh` 는 `DEPLOY_DIR`(= `~/suriefing`)이 러너 작업 폴더 *안쪽*일 때만 중단한다. 이 구성은 반대(러너가 `DEPLOY_DIR` 안)라 해당하지 않는다.

### 러너 두 개가 충돌하지 않게 하는 법
같은 노트북에 러너를 둘 설치해도 아래 4가지만 지키면 부딪히지 않는다.
1. **라벨로 job 분리**: 배포 job 은 `[self-hosted, api]`, 크롤러 job 은 `[self-hosted, crawler]`. 라벨이 맞는 러너만 job 을 받으므로 크롤러가 배포 러너로, 배포가 크롤러 러너로 가는 일이 없다. (라벨 없이 `self-hosted` 만 쓰면 아무 러너나 가져간다.)
2. **폴더·이름 분리**: 러너마다 별도 폴더(`~/suriefing/runners/api`, `~/suriefing/runners/crawler`)에 압축을 풀고 이름도 다르게 한다. 작업 폴더(`_work`)가 각자 따로라 체크아웃과 `.env` 가 섞이지 않는다.
3. **서비스도 따로**: 각 폴더에서 `sudo ./svc.sh install && sudo ./svc.sh start` (systemd 유닛이 폴더별로 생긴다).
4. **공유 자원은 러너 밖에**: DB·설정은 `~/suriefing` 바로 아래(배포 러너만 씀)에 있고, 크롤러는 DB 에 직접 접근하지 않고 공개 주소 `API_BASE_URL` 로 API 를 호출한다. 두 워크플로의 `concurrency` 그룹(`deploy-api`, `crawler`)도 달라서 서로 기다리지 않는다.

```bash
# 저장소 Settings > Actions > Runners > New self-hosted runner 에서 받은 다운로드 주소·토큰을 쓴다 (토큰은 러너마다 새로 발급)
mkdir -p ~/suriefing/data ~/suriefing/backups ~/suriefing/runners/api ~/suriefing/runners/crawler

cd ~/suriefing/runners/api        # 여기서 러너 압축 해제 (curl -o … && tar xzf …)
./config.sh --url https://github.com/<소유자>/<저장소> --token <토큰> --name suriefing-api     --labels api     --unattended
sudo ./svc.sh install && sudo ./svc.sh start

cd ~/suriefing/runners/crawler    # 여기서 러너 압축 해제
./config.sh --url https://github.com/<소유자>/<저장소> --token <토큰> --name suriefing-crawler --labels crawler --unattended
sudo ./svc.sh install && sudo ./svc.sh start
```
- `api` 러너는 실행 계정이 `docker` 그룹이어야 한다. `crawler` 러너는 인터넷만 되면 된다(워크플로가 uv 를 설치).
- 러너가 둘 다 같은 계정이면 서로의 파일을 읽을 수 있다. 신경 쓰이면 계정을 나눈다(`api` 러너만 docker 권한).
- 상태 확인/중지: 각 러너 폴더에서 `sudo ./svc.sh status` / `stop`. 제거: `sudo ./svc.sh uninstall` 후 `./config.sh remove --token <토큰>`.

**한 번만 준비**
1. 노트북에 Docker + compose 설치, 위 명령으로 `~/suriefing/runners/` 아래에 러너 2개 등록.
2. 저장소 Secret `ENV_FILE` 에 `.env` 전체를 붙여 넣는다 ([.env.example](.env.example) 기준 운영 값).
   - `JWT_SECRET`·`INTERNAL_API_KEY` 변경, `DEV_LOGIN_ENABLED=false`, `CLIENT_URL`/`CORS_ORIGINS`=프론트 주소, `KAKAO_REDIRECT_URI=https://api.suriefing.com/auth/kakao/callback`, `ROOT_PATH` 는 비움
   - `API_BASE_URL=https://api.suriefing.com` (크롤러가 공개 주소로 호출. 컨테이너 포트는 밖에 열지 않는다)
   - `TUNNEL_TOKEN=<Cloudflare 터널 토큰>` — 한 줄, 줄 끝에 주석을 붙이지 않는다. 배포 시 `tunnel.env` 로 분리되어 터널 컨테이너에만 전달된다(크롤러 `.env` 에서도 제외).
   - 값을 바꾸면 Secret 수정 후 deploy-api 수동 실행. 크롤러는 다음 실행부터 반영.
3. Cloudflare 터널 Public hostname: `api.suriefing.com` → **`http://api:8000`** (compose 서비스 이름. `localhost` 가 아니다).
4. 노트북이 arm64 면 저장소 변수 `DOCKER_PLATFORMS=linux/arm64`. 설정 폴더 변경은 변수 `DEPLOY_DIR`.
5. 이전 서버의 DB 를 옮기려면 배포 전에 `suriefing.db` 를 `~/suriefing/data/` 에 복사한다.
6. 저장소가 public 이면 외부 PR 이 러너에서 실행되지 않도록 fork PR 승인 필수로 설정.

**cronjob.org 설정**
- 공통: `POST https://api.github.com/repos/<소유자>/<저장소>/actions/workflows/crawler.yml/dispatches`, 헤더 `Authorization: Bearer <토큰>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, 성공 응답은 204.
- 토큰: GitHub fine-grained PAT, **이 저장소만** + 권한 `Actions: Read and write` 하나만.
- 매일 08:00(KST, 시간대를 Asia/Seoul 로): 본문 `{"ref":"main","inputs":{"reminders":"true"}}` — 크롤링 후 새 공지·팔로우 건물 소식·일정 D-n 알림이 한 번에 나간다.
- 알림은 크롤링이 끝날 때마다 나가므로, 더 자주 크롤링하는 작업(예: 30분마다 `{"ref":"main"}`)을 추가하면 새 공지가 있을 때마다 알림이 간다. 하루 한 번만 받게 하려면 08:00 작업만 둔다.

**운영 팁**
- 로그: `docker logs -f suriefing-api` / `suriefing-tunnel`. 백업: `~/suriefing/backups/` 최근 14개. 롤백 후 마이그레이션은 되돌리지 않으므로 필요하면 최신 백업을 `data/suriefing.db` 로 복원.
- 마이그레이션 `0006`(활동은 일정 하나)은 기존 신청 기간을 별도 활동·일정으로 나누고 컬럼을 지운다. SQLite `ALTER TABLE DROP COLUMN`(3.35 이상)을 쓰며 이미지(python 3.12 bookworm)는 충족한다. 되돌리면 컬럼만 되살아나고 분리한 활동은 합쳐지지 않는다.
- 수동 배포: `DEPLOY_DIR=~/suriefing API_IMAGE=ghcr.io/<소문자 아이디>/<저장소>-api IMAGE_TAG=<SHA 또는 latest> ./deploy/deploy.sh` (`ENV_FILE` 이 없으면 폴더의 `.env`·`tunnel.env` 사용)
- 로컬 개발: `uv run uvicorn suriefing.api.main:app --port 8000`.
- 프론트(Vercel, HTTPS)에서 호출하려면 API 도 HTTPS 여야 하고(푸시도 HTTPS 필요) `CORS_ORIGINS` 에 프론트 주소를 넣는다.

## 알려진 한계
- **정기 크롤러는 소스당 목록 1쪽(10~30건)만 본다.** 게시판은 여러 쪽을 지원하지만(백필은 쪽을 넘기며 지난 글을 모은다), 정기 실행은 학교 서버 부하와 속도를 위해 최근 1쪽만 읽는다. 하루 한 번 돌릴 때 한 게시판에 하루 새 글이 한 쪽보다 많이 올라오면 일부를 놓칠 수 있다. 그럴 땐 실행 횟수를 늘리거나 백필 `scan` 으로 채운다.
- **AI 분석은 같은 공지도 호출마다 조금씩 달라질 수 있다**(예: 같은 날의 세부 안내가 별도 활동이 되기도 함). 프롬프트를 고칠 때는 문제 공지로 여러 번 확인한다. 이미 저장된 글은 `backfill reanalyze` 로 다시 분석해야 새 기준이 적용된다.
- **공지↔건물 연결은 AI가 뽑은 `buildings` 기준이다**(프롬프트에 캠퍼스 건물 목록을 준다). 캠퍼스맵의 '관련 공지'(공지의 건물)와 '활동'(활동마다의 건물)을 AI가 각각 따로 판단해 저장한다. AI 판단이 틀리면 엉뚱한 건물에 붙거나 빠질 수 있고, 활동의 건물도 장소도 없는 건물 소식은 공지의 관련 건물이 하나뿐일 때만 그 건물에 붙고, 둘 이상이면 어느 건물에도 붙지 않는다(건물이 하나도 없으면 캠퍼스 전체 소식). 이미 저장된 공지는 `backfill reanalyze` 후 `apply`로 다시 분석해야 새 연결이 적용된다. 건물 33개(지도에 없는 3곳 포함)의 좌표는 OpenStreetMap·수원대 공식 캠퍼스맵 기준이다(`shared/seed/buildings.py`).
- **전공은 자유 입력이다.** 공지 대상 학과와 이름이 달라 맞지 않을 수 있다(단과대·학부 선택 방식으로 바꾸는 작업은 아직 하지 않았다).
- 알림은 크롤링이 끝난 시점에 한 번 나간다. 크롤링을 하루 한 번만 하면 새 공지 알림도 하루 한 번이다.
- 자동 테스트는 카카오, Anthropic, 푸시 서버 호출을 mock 으로 대체한다(실제 호출 확인은 문제 공지로 직접 돌려 본다).
