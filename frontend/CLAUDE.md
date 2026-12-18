# Suriefing — 수원대학교 공지 브리핑 서비스

> 수원대학교 교내 공모전 프로젝트. 이 저장소는 **프론트엔드**만 담당한다 (백엔드는 별도 팀원 담당).
> 최종 기획서가 없어 1·2주차 회의록을 바탕으로 정리한 문서다. 두 회의 내용이 다르면 **2주차를 우선**한다.

## 1. 문제 정의

수원대 홈페이지는 공지가 여러 게시판에 흩어져 있고 가독성이 낮아, 학생이 학교 돌아가는 상황을 주기적으로 확인하기 어렵다.
→ 흩어진 공지를 모아 **요약·분류·개인화**해서 보여주고, 일정 관리와 알림까지 이어지게 한다.

- 대상: 수원대학교 구성원 (학부생 중심, 교직원·대학원생·외국인 유학생 포함)

## 2. MVP 범위 — 수집 대상 공지 채널

백엔드 크롤러가 수집하는 채널(`GET /channels`, key 는 크롤러 소스 key 와 같다):

| key                  | 표시명     |
| -------------------- | ---------- |
| `notice_main`        | 통합공지   |
| `notice_scholarship` | 대출·장학  |
| `dorm`               | 기숙사     |
| `notice_job`         | 취업지원   |
| `library`            | 중앙도서관 |
| `notice_grad`        | 대학원     |
| `dsml`               | DS&ML센터  |

크롤링·분류·LLM 요약은 백엔드(`backend/`)가 수행하고, 프론트는 API 결과를 표시한다. 채널 칩은 `/channels` 응답으로 그린다 (영어 이름은 `channelKey.<key>` 사전, 없으면 백엔드 이름).

## 3. 페이지 구성 (하단 탭 메뉴 5개)

| 탭         | 경로(안)    | 주요 기능                                                                                                                                                                                                                                     |
| ---------- | ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 홈         | `/`         | 공지 목록 (LLM 한 줄 요약), 남은 일정 표시, 정렬(중요도순·최신순·마감임박순), 검색, 채널 + 세부 필터(맞춤만·중요/긴급만·읽지 않은 공지만·저장한 공지만) + 대상자 필터(교직원·대학원생·재학생 + 학년), 공지 별표 저장, 공지별 "일정 추가" 버튼 |
| 학식       | `/meal`     | 학식 메뉴 (데이터 출처·형태는 백엔드와 협의 필요)                                                                                                                                                                                             |
| 일정       | `/schedule` | 캘린더. 공지에서 추가한 일정 + 학사 일정                                                                                                                                                                                                      |
| 캠퍼스맵   | `/map`      | 캠퍼스 지도, 건물별 **팔로우** 버튼 (팔로우한 건물 관련 공지 우선 노출 등)                                                                                                                                                                    |
| 유저(설정) | `/my`       | 프로필·설정 (아래 4절)                                                                                                                                                                                                                        |

- 로그인 페이지/콜백 처리 화면은 탭과 별도로 둔다 (`/login` 등).
- 홈 브리핑 카드의 '읽지 않은 맞춤 공지 n건'(`unread_count` = 읽지 않은 **맞춤** 공지 수, 2026-12-18~): '읽지 않은 공지 보기'를 누르면 페이지를 옮기지 않고 아래 공지 목록을 '맞춤만' + '읽지 않은 공지만'(다른 세부 필터·채널·검색은 해제)으로 바꾸고 목록으로 스크롤한다 — 배너 숫자와 목록 개수가 같은 기준
- `/notices`: 읽지 않은 공지 (비로그인이 브리핑 카드를 누르면 온다 — 로그인 안내). 최근 7일(백엔드 `UNREAD_DAYS`) 안의 안 연 공지만, 비로그인은 로그인 안내
- 모바일 우선(PWA) 레이아웃. 하단 탭 바 고정.

## 4. 유저 정보 / 설정 항목

개인화(공지 필터링·중요도 판단)에 쓰인다.

- 소속(화면 문구는 '신분'이 아니라 '소속'): 학부생 / 대학원생 / 교직원 (+ 외국인 유학생 스위치)
- 학적 상태: 재학 / 휴학 / 졸업 — 교직원은 받지 않는다
- 학년 — 재학·휴학 중인 학부생만 (졸업이면 학년 칸을 숨기고 null 로 저장)
- 전공(학과) — 학생만. 교직원은 소속 부서를 받지 않는다 (백엔드도 null 로 저장)
- ~~학점~~ — 회의록에 있었으나 용도가 불분명해 제외 (2026-11-17)
- 기숙사 거주 여부 — 학생만
- 외국인 유학생 여부 — 학생만 (교직원은 항목 없음)
- 셔틀버스 이용 여부 — 모두 (백엔드 `shuttle_user`, 2026-12-11 추가 요청. 백엔드 반영 전에는 저장되지 않는다)
- 언어 설정 (한국어 / 영어)

## 5. 로그인 — 카카오 OAuth (백엔드 주도, JWT Bearer)

> 1주차 Google OAuth → 2주차 카카오 OAuth. 토큰 방식은 백엔드 구현에 맞춰 **쿠키가 아니라 JWT Bearer**로 바뀌었다.

1. 프론트: 로그인 버튼 → `{API}/auth/kakao/login` 으로 **페이지 이동** (fetch 아님)
2. 백엔드: state 생성 → 카카오 인증 → 콜백에서 유저 생성/조회 → JWT 발급
3. 백엔드가 `{CLIENT_URL}/auth/callback#token=JWT` 로 redirect (실패 시 `?error=사유`)
4. 프론트 [/auth/callback](src/routes/auth/callback/+page.svelte): 토큰을 localStorage(`suriefing:token`)에 저장하고 주소창에서 지운 뒤 `GET /users/me` 로 로그인 상태 확인 → **로그인 전에 보던 페이지**(없으면 홈)
   - 돌아갈 페이지는 [return-to.ts](src/lib/return-to.ts) 가 sessionStorage 에 적어 둔다 (`/login` 으로 오기 직전 페이지, 또는 카카오 버튼을 누른 페이지). 같은 사이트 경로만 받는다
5. 이후 모든 요청에 `Authorization: Bearer <JWT>` ([api/client.ts](src/lib/api/client.ts))
6. 401(토큰 만료·무효) → 토큰을 지우고 비로그인 상태로 전환. **토큰 갱신(refresh) API는 없다** — 만료(기본 30일)되면 다시 로그인
7. 로그아웃 = 토큰 삭제 (서버 API 없음)
8. 회원 탈퇴 = **카카오 재로그인으로 본인 확인**: `POST /auth/kakao/withdraw` → 받은 `redirect_url`(카카오 `prompt=login`)로 이동 → 서버가 같은 카카오 계정인지 확인하고 **카카오 연결 끊기(unlink)** + 계정 삭제 → `/auth/callback?withdrawn=1` (다른 계정이면 `?error=account_mismatch&intent=withdraw`). 개발용 계정은 `redirect_url: null` 로 바로 삭제. `DELETE /users/me` 는 개발용 계정만 된다

- 토큰을 localStorage 에 두는 건 팀 결정 (XSS 에 취약하므로 외부 스크립트를 늘리지 않는다)
- 카카오 키가 없는 개발 환경: 백엔드 `DEV_LOGIN_ENABLED=true` + 프론트 `PUBLIC_DEV_LOGIN=true` → 로그인 화면의 '개발용 로그인' 버튼 (`POST /auth/dev-login`). 운영에서는 둘 다 끈다
- 비로그인도 공지·학식·건물을 볼 수 있다 (개인화·일정 담기·팔로우만 로그인 필요)

## 6. 역할 분담

**백엔드**: 공지 채널 크롤링·분류, LLM 요약/중요도 산정, PWA 푸시 알림 발송, API 라우트, 로그인 로직

**프론트 (이 저장소)**:

- 디자인 — 완성도 높게 ("기깔나게"). 공모전 심사용이므로 첫인상이 중요
- PWA 설정 (manifest, 서비스워커, 홈 화면 추가, 푸시 알림 구독)
- 정적 배포
- 캠퍼스맵 구현

## 7. 기술 스택 / 프로젝트 설정

- SvelteKit (`@sveltejs/kit` 3) + Svelte 5 (**runes 모드 강제**: `$state`, `$derived`, `$props` 사용, 레거시 `export let`·`$:` 금지)
- TypeScript, Tailwind CSS v4 (`src/routes/layout.css`에서 import), ESLint, Prettier
- SvelteKit 설정은 `svelte.config.js`가 아니라 [vite.config.ts](vite.config.ts)의 `sveltekit({...})` 안에 있다
- 정적 배포: `@sveltejs/adapter-static` + `fallback: 'index.html'` (SPA 모드)
  - [src/routes/+layout.ts](src/routes/+layout.ts)에서 `ssr = false` — 모든 데이터는 클라이언트에서 API로 가져온다
  - 서버 전용 기능(`+page.server.ts`, `+server.ts`, form actions, private env) 사용 금지
- 로고 등 정적 자산: `static/` (`logo.svg`, `logo/` = 꽉 찬 정사각형 → maskable 아이콘, `round-logo/` = 둥근 모서리 → 일반 아이콘)

명령어:

```
npm run dev       # 개발 서버
npm run build     # 정적 빌드 → build/
npm run check     # 타입 체크
npm run lint      # prettier + eslint
npm run format
```

### Kit 3 규칙 (Kit 2 자료와 다름 — 주의)

- 내부 import는 `$lib`이 아니라 **`#lib/...`** 이고 **확장자를 꼭 붙인다**: `#lib/types.ts`, `#lib/stores/session.svelte.ts`, `#lib/api/index.ts`
- 환경 변수: [src/env.ts](src/env.ts)에서 `defineEnvVars`로 선언 → `import { PUBLIC_API_BASE_URL } from '$app/env/public'`
  - `PUBLIC_API_BASE_URL`: 백엔드 주소 (기본 `http://localhost:8000`)
  - `PUBLIC_USE_MOCK`: `true` 면 백엔드 없이 목업으로 동작 (기본 `false` = 실제 백엔드)
  - `PUBLIC_DEV_LOGIN`: `true` 면 로그인 화면에 개발용 로그인 버튼
  - 백엔드 `CORS_ORIGINS`·`CLIENT_URL` 에 프론트 주소(로컬은 `http://localhost:5173`)가 들어 있어야 한다
- 링크는 `resolve('/route')`, 정적 파일은 `asset('logo.svg')` (`$app/paths`). ESLint가 resolve 없는 href를 막는다
- 서비스워커: [src/service-worker/index.ts](src/service-worker/index.ts) (전용 tsconfig 있음). `self`는 `$app/service-worker`, 파일 목록은 `$app/manifest`, `version`은 `$app/env`
- 폰트(Pretendard) CSS는 `layout.css`가 아니라 `+layout.svelte`에서 import (Tailwind `@import`로 넣으면 Windows에서 woff2 경로가 깨짐)

### 다국어 (한국어 / 영어)

- 화면 문구는 직접 쓰지 말고 `t('key')` 사용 (`import { t } from '#lib/i18n/index.svelte.ts'`). 새 문구는 [ko.ts](src/lib/i18n/ko.ts)와 [en.ts](src/lib/i18n/en.ts)에 같은 키로 추가 (en 누락 시 타입 에러)
- 날짜 표기는 `#lib/utils/date.ts` 함수(formatDayLong 등)를 쓰면 언어에 맞게 바뀐다
- 언어는 기기(localStorage)에 저장하고, 로그인 사용자는 서버 설정(`PATCH /users/me/settings` 의 `language`)에도 저장. 기기에 저장값이 없으면 서버 설정 → 브라우저 언어 순
- 공지 제목·요약·학식 메뉴 등 백엔드 데이터는 번역하지 않는다

### 이용 가이드

- [GuideDialog.svelte](src/lib/components/GuideDialog.svelte): 4단계 안내. 기기당 처음 한 번 자동 표시(첫 방문, 새 기기에서 첫 가입·로그인) — localStorage `guide-seen`
- 프로필이 비어 있는 로그인 사용자(막 가입)는 마지막 버튼이 '내 정보 설정하기' → /my
- 좌우 스와이프로 단계 이동, 아래는 [이전 화살표] [단계 점(가운데)] [다음 화살표/시작하기]
- 마이 > 앱 설정 > '이용 가이드 다시 보기'

### 캠퍼스 건물 데이터

- [src/lib/campus.ts](src/lib/campus.ts): OpenStreetMap(Overpass API)에서 캠퍼스 범위의 이름 있는 건물·시설을 조회하고 지도 라벨과 대조해 정리 (2026-11-17). 캠퍼스 밖 시설(화성여객 등)은 제외
- 건물 이름·좌표는 이 정적 데이터가 기준이다. 백엔드 `/buildings`(DB 숫자 id, 공지 수, 팔로우 여부)와는 **이름으로 연결**한다 → [building-map.ts](src/lib/building-map.ts). 백엔드 시드가 이 목록과 같은 이름·좌표로 만들어져 있어 그대로 연결된다. 고운학사 A·B·C동은 2026-12-14 부터 백엔드와 같은 '기숙사' 한 곳(id `dorm`, 부제 '고운학사 A·B·C동')으로 합쳤다. 연결된 건물만 팔로우·관련 공지가 동작한다 (연결 안 되면 팔로우 버튼이 숨겨진다)
- **건물 이름·좌표를 바꾸면 백엔드 시드(`backend/suriefing/shared/seed/buildings.py`)와 맞아야 한다** — 백엔드 테스트 `tests/test_seed.py` 가 프론트 `campus.ts` 의 이름·좌표가 시드에 있는지 검사하고, 백엔드 배포 워크플로가 이 테스트를 돌린다. 시드 변경은 백엔드 담당자에게 요청한다 (2026-12-11 부터 백엔드는 직접 고치지 않는다)
- **건물 소식**(정전·단수·인터넷·공사·행사·개방 — 개방은 시험기간 열람실 24시간 개방·기숙사 통금 해제처럼 한시적으로 늘려 여는 것, 팔로우 알림 대상 아님): 백엔드가 공지 분석(AI)의 활동 세부 일정에서 만든다 — 건물별은 `GET /buildings` 의 `alerts`, 특정 건물이 없는 캠퍼스 전체 소식은 `GET /campus/alerts` (진행 중이거나 30일 안에 시작, `active` 로 진행 중/예정 구분). 지도 마커·건물 목록에는 진행 중인 종류만, 상세·캠퍼스 소식에는 예정까지 기간과 함께 보여준다 ([building-alerts.ts](src/lib/building-alerts.ts))
- 모바일 캠퍼스맵: 선택한 건물 카드는 지도를 가리지 않게 **지도 아래**에 (태블릿은 지도 위, PC 는 왼쪽 목록 위)
- 지도 출처 표기(© OpenStreetMap)는 지우지 않는다 (ODbL)
- 이름은 수원대 공식 캠퍼스맵 기준: OSM '체육대학' → '체육관'(id `gym`). '문화예술융합대학(아마랜스홀)'은 OSM에 이름이 없어 공식 지도의 위치·모양으로 건물(way 485980397)을 추정해 추가함 — 실제 위치 확인 필요

### 건물 층별 안내 (도면·호실)

- 원본: `static/data/suwon_campusmap/<번호_건물명>/info.json` + `도면/*.png` (수원대 홈페이지 캠퍼스맵 수집본, 파일은 수정하지 않음)
- [src/lib/floors.ts](src/lib/floors.ts): 우리 건물 id ↔ 데이터 폴더 매핑(23곳), 건물 선택 시 info.json 을 받아 층(B4…1F…RF)·호실·도면 핀으로 변환
  - 도면 위 호실 좌표는 원본 사이트 기준이라 `left - 180px` 해야 도면(960px) 좌표가 됨 (여러 도면에 겹쳐 확인)
  - 좌표는 '도면을 폭 960px 로 줄인 화면' 기준 — 세로 비율은 `naturalHeight × 960 / naturalWidth` 로 나눈다. 미래혁신관 도면 11장만 폭이 960 이 아니라서 naturalHeight 로 나누면 라벨이 위로 쏠린다
  - 자리표시 호실(000)은 제외
- [FloorGuide.svelte](src/lib/components/FloorGuide.svelte): 층 탭 + 도면(호실 번호 핀) + 호실 목록 + 건물 내 호실 검색. 모바일 전체 화면, 태블릿·PC 큰 창
- 데이터에 도면이 없는 건물: 벨칸토아트센터·야외음악당·기숙사 (데이터 자체에 층 정보 없음)
- 서비스워커는 `/data/` 를 미리 받지 않음 (수 MB) — 열어본 건물만 캐시

## 8. 프론트 구조

```
src/
  env.ts                  환경 변수 선언
  lib/
    types.ts              화면 모델 타입 (백엔드 응답을 api/mappers.ts 에서 이 모양으로 변환)
    constants.ts          이용 가이드용 채널 key
    building-map.ts       프론트 건물 ↔ 백엔드 건물 이름 연결
    push.ts               웹 푸시 구독 (VAPID → subscribe → 서버 등록)
    campus.ts             캠퍼스 건물·시설 32곳 (OSM 기반 실제 좌표, 한/영 이름) — 프론트 정적 데이터
    floors.ts             건물 층별 안내 데이터 로더 (static/data/suwon_campusmap)
    i18n/                 ko.ts(기준)·en.ts 사전 + t() 함수
    utils/calendar.ts     달력 한 주의 일정 막대 배치 (기간 일정을 한 막대로 이어 그리고, 겹치면 줄을 나눈다)
    api/types.ts          Api 인터페이스 (실제·목업 공통)
    api/real.ts           실제 백엔드 호출 + 변환
    api/mappers.ts        백엔드 응답(snake_case, 숫자 id) → 화면 모델
    api/client.ts         fetch 래퍼 — Bearer 토큰, 401 → 토큰 삭제·비로그인 전환
    api/auth.ts           토큰 저장 (localStorage)
    api/index.ts          PUBLIC_USE_MOCK 에 따라 real/mock 선택
    mock/                 목업 API·데이터 (날짜는 오늘 기준 상대값, localStorage 저장)
    stores/*.svelte.ts    전역 상태 (runes 클래스): session, schedule, home·map(페이지 상태 유지), bookmarks, app(테마·PWA 설치), notify(알림 권한·구독, 홈 '알림 켜기' 안내), toast
    return-to.ts          로그인 후 돌아갈 페이지 (sessionStorage)
    seo-pages.js          페이지별 제목·설명 (Seo.svelte + 빌드 후 scripts/seo-pages.js)
    components/           Sidebar(태블릿 레일/PC), BottomNav(모바일), NoticeItem, CampusMap(Leaflet) 등
  routes/
    /                     홈 (브리핑 카드→읽지 않은 공지, 알림 켜기 안내, 다가오는 일정, 공지 검색·정렬·채널·세부 필터 / PC 우측 패널)
    /notices              읽지 않은 공지
    /notices/[id]         공지 상세 (AI 요약, 원문 링크, 일정 추가)
    /meal /schedule /map /my /login /terms /privacy
    /auth/callback        카카오 로그인 후 토큰 받는 곳
  service-worker/         PWA 캐시 + 푸시 수신
static/manifest.webmanifest
```

### 반응형 3단계

| 구간   | 폭                  | 내비게이션                                   |
| ------ | ------------------- | -------------------------------------------- |
| 모바일 | < 768px (`md` 미만) | 상단 페이지 헤더 + 하단 탭 바                |
| 태블릿 | 768–1279px (`md`)   | 좌측 아이콘 레일                             |
| PC     | ≥ 1280px (`xl`)     | 좌측 라벨 사이드바 + 페이지별 2단(우측 패널) |

### 디자인 규칙

- 색은 로고에서만: navy `#1a2b4c`, cyan `#12b8d6`, 흰색 + navy 기운의 회색 단계. 토큰은 [layout.css](src/routes/layout.css)에 정의
  - Tailwind 클래스: `bg-canvas`, `bg-surface`, `bg-subtle`, `border-line`, `text-fg / fg-2 / fg-3`, `bg-brand text-on-brand`(주요 버튼), `text-accent-ink`, `bg-accent-soft`, 고정색 `bg-navy`, `bg-cyan`
  - cyan은 점·D-day·작은 라벨 등 **포인트에만**. 넓은 면적에 쓰지 않는다
  - 예외: 카카오 로그인 버튼은 카카오 가이드 색(#FEE500)
- 이모지 사용 금지. 아이콘은 [Icon.svelte](src/lib/components/Icon.svelte)의 선 아이콘만 쓰고, 장식용 아이콘은 넣지 않는다
- 다크 모드: 시스템 설정 따름 + 마이 페이지에서 수동 전환 (`data-theme`)
- AI 요약이 보이는 곳에는 "원문 확인" 안내를 함께 둔다
- 파비콘: `static/favicon.ico`(16·32·48)·`favicon-48/96/192.png`(round-logo 에서 만든 것)·`logo.svg` 를 [app.html](src/app.html) 에 정적으로 선언 — 구글 검색은 `/favicon.ico`·48px 배수 PNG 를 본다. 파일이 없으면 SPA 폴백이 HTML 을 돌려주므로 실제 파일로 둔다
- 페이지 제목·메타: [Seo.svelte](src/lib/components/Seo.svelte) (`<svelte:head><title>` 직접 쓰지 않는다)
  - 제목: `[페이지명] | Suriefing`, 홈만 `Suriefing`, 공지 상세는 `공지 | {공지 제목}`
  - OG·설명 태그는 [app.html](src/app.html) 에 한 벌만 두고 Seo 가 내용만 바꾼다. 페이지별 설명은 [seo-pages.js](src/lib/seo-pages.js)
  - SPA 라 링크 미리보기 봇(카카오톡 등)은 JS 를 안 돌린다 → `npm run build` 끝에 [scripts/seo-pages.js](scripts/seo-pages.js) 가 페이지별 HTML(`build/meal/index.html` 등)을 만든다. **새 페이지를 만들면 seo-pages.js 에 추가**
  - 공지 상세(`/notices/:id`)는 수가 많아 빌드 때 만들 수 없어서 [middleware.js](middleware.js)(Vercel Routing Middleware)가 **링크 미리보기 봇이 열 때만** 백엔드에서 공지를 받아 제목(`공지 | 제목`)·요약을 태그에 넣는다. 사람이 열 때는 그냥 지나간다
  - 검색엔진: 같은 빌드 후 스크립트가 `build/sitemap.xml`(seo-pages.js 에서 `changefreq` 가 있는 페이지)과 `build/robots.txt`(사이트맵 위치, `/auth/` 제외)를 만든다. Google Search Console 에는 `https://suriefing.com/sitemap.xml` 을 등록. 로그인·마이·읽지 않은 공지는 `noindex`
  - og:image(`static/og-image.png`, 1200×630) 절대 주소: 빌드 환경변수 `SITE_URL` → 없으면 Vercel 의 `VERCEL_PROJECT_PRODUCTION_URL` → 없으면 `https://suriefing.com`
- 좌우 스와이프는 [actions/swipe.ts](src/lib/actions/swipe.ts) (`use:swipe={{ onleft, onright }}`, 터치만) — 이용 가이드(단계)·학식(날)·달력(달)
- 홈 공지 목록의 정렬·채널·검색어·세부 필터·불러온 목록은 [home.svelte.ts](src/lib/stores/home.svelte.ts) (페이지 밖)에 둔다 → 공지를 보고 돌아와도 그대로이고 스크롤도 되살아난다 (5분 지나면 새로 받음). 상세를 열면 `homeState.markRead` 로 목록의 읽음 점도 지운다
- 홈 세부 필터: 맞춤만·중요/긴급만·읽지 않은 공지만은 항상 보이고, 검색창 오른쪽 필터 아이콘으로 펼치면 같은 줄 끝에 '저장한 공지만', 아래 줄에 대상자(+학년)가 나온다(`homeState.filterOpen`, 기본 접힘, 필터 초기화와 무관). 접힌 채 켜진 필터가 있으면 아이콘에 개수 배지
- 캠퍼스맵도 같은 방식: 선택한 건물·필터·검색어·지도 위치(확대 포함)·받아 둔 건물 목록은 [map.svelte.ts](src/lib/stores/map.svelte.ts). 지도 위치를 되살릴 때는 `CampusMap` 이 처음 맞춤(fitBounds)·선택 건물로 날아가기를 하지 않는다(`initialView`, 위치는 `onviewchange`). 로그인 상태·계정이 바뀌면 `reset()`. 메모리에만 두므로 새로고침하면 처음 상태. 선택한 건물(마커·목록)을 다시 누르면 선택 해제 (지도 시점은 그대로)
- 날짜 표기: 공지 게시일은 연도까지 `2026-11-26 (목)` (`formatDateYmd`, '게시' 글자 없이)
- 일정 삭제는 확인창([DeleteEventDialog](src/lib/components/DeleteEventDialog.svelte)) — 같은 공지에서 담은 다른 일정(신청·발표·행사 등)이 있으면 '이 일정만 / 연관된 일정 모두'. 같은 일정의 세부 일정 줄은 그 일정과 함께 지워지고 연관 일정으로 세지 않는다
- 대화상자는 [Modal.svelte](src/lib/components/Modal.svelte) 로 (모바일 하단 시트·PC 가운데 창, 바깥 클릭·Esc 로 닫힘). 이용 가이드·탈퇴·저장 안 함 확인이 쓴다
- 스위치는 [Switch.svelte](src/lib/components/Switch.svelte) — 제목·설명을 포함한 **줄 전체**가 눌리는 영역
- 세그먼트(라디오 그룹)는 [Segmented.svelte](src/lib/components/Segmented.svelte) — 선택 표시가 미끄러져 옮겨 간다
- 빨간색(`bg-danger`, `text-danger`)은 회원 탈퇴처럼 되돌릴 수 없는 동작에만
- 예외: 캠퍼스맵 건물 소식은 **종류별 색**(정전 앰버·단수 파랑·인터넷 보라·공사 주황·행사 초록·개방 하늘) — `--alert-*` 토큰(라이트·다크), 칩은 `alertTone(kind)`, 지도 마커는 가장 급한 종류의 색. 색만으로 구분하지 않게 글자(정전 등)를 항상 함께 보여준다
- 읽지 않은 공지: 목록 왼쪽 하늘색 점(`bg-cyan`, #12B8D6). 읽은 공지는 한 단계 흐리게
- 다크 모드는 바탕·카드·선·보조 글자 단계를 넓게 둔다 (구분이 안 된다는 피드백, 2026-12-11)
- PWA: 앱 이름은 `Suriefing`. 하단 탭 바는 **불투명** 바탕색 — 반투명이면 아래로 지나가는 내용에 따라 탭 바·시스템 영역 색이 바뀌어 보인다. 상태 표시줄·시스템 내비게이션 바 색(theme-color)은 바탕색(`--canvas`)과 맞추고, 마이에서 테마를 직접 고르면 [app.svelte.ts](src/lib/stores/app.svelte.ts) `syncThemeColor` 가 바꾼다. 하단 탭 바도 바탕색
- 애니메이션은 짧고 절제해서(대략 0.25초 이내) — '동작 줄이기' 설정이면 모두 끈다
  - 페이지 전환: View Transitions ([+layout.svelte](src/routes/+layout.svelte) 의 `onNavigate`, 스타일은 [layout.css](src/routes/layout.css)). 사이드바·하단 탭은 `view-transition-name` 으로 고정
  - 목록·카드 등장: [motion.ts](src/lib/motion.ts) 의 `in:rise={{ delay: stagger(i) }}`
  - 로딩: 화면 맨 위 [TopProgress](src/lib/components/TopProgress.svelte)(API 요청·페이지 이동이 150ms 넘게 걸릴 때), [Skeleton](src/lib/components/Skeleton.svelte) shimmer
  - ⚠️ API 요청 카운터([loading.svelte.ts](src/lib/stores/loading.svelte.ts))는 `untrack` 으로 바꾼다. 화면의 `$effect` 안에서 요청이 시작되므로, 추적되면 effect 가 무한 반복된다(`effect_update_depth_exceeded`)
- 푸시 알림: 큰 아이콘은 컬러 로고, 작은 아이콘(badge)은 [static/notification-badge.png](static/notification-badge.png) — Android 는 badge 를 투명 배경의 흰색 단색으로만 그리므로 컬러 이미지를 쓰지 않는다

### 백엔드 API 연동 (backend/docs/03_API명세.md, 로컬 `/docs`·`/openapi.json` 이 정답)

| 화면           | 호출                                                                                                                                 |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| 로그인         | `GET /auth/kakao/login` (이동), `POST /auth/dev-login` (개발용)                                                                      |
| 내 정보·설정   | `GET /users/me`, `PUT /users/me/profile`, `PATCH /users/me/settings` (알림·테마·언어)                                                |
| 홈             | `GET /home` (브리핑 숫자·`unread_count`·마감 1건·오늘 학식), `GET /channels`, `GET /posts?sort&channel&q&important&for_me&page&size` |
| 읽지 않은 공지 | `GET /posts?unread=true` (로그인 필요)                                                                                               |
| 공지 상세      | `GET /posts/{id}` (요약·본문·대상·첨부 여부)                                                                                         |
| 일정           | `GET /schedule/month?year&month`, `GET /schedule/upcoming`, `POST /me/events {post_id}`, `DELETE /me/events/{id}`                    |
| 학식           | `GET /cafeteria/week?date` (식당 → 끼니 → 코너)                                                                                      |
| 캠퍼스맵       | `GET /buildings`, `PUT·DELETE /buildings/{id}/follow`, `GET /posts?building_id=`                                                     |
| 푸시           | `GET /push/vapid-key`, `POST·DELETE /push/subscriptions`. 알림 payload `{title, body, url, tag}`                                     |

주의할 점:

- 공지 정렬 `importance` 는 서버 기준. 중요도는 `urgent`(긴급)·`required`(필수)·`recommended`·`normal` — '중요' 배지는 앞의 둘에만
- **활동별 일정**: 공지 상세의 `activities` 가 있으면 공지 단위가 아니라 활동마다 `POST /me/events {activity_id}` 로 담는다. 상세 하단에는 '원문 보기'만 있다 (2026-12-18~ 하단 '일정에 추가' 없음)
  - **활동 = 일정 하나** (2026-12-16~): 신청 기간·합격자 발표·행사 일시·납부 기간이 각각 별도 활동이다 (신청 기간은 제목에 '신청·접수·제출'). 신청 칸(`apply_*`)·일정의 `phase` 는 없어졌다
  - **마감일만 있는 활동**은 `start_date` 가 null 이고 `end_date`·`end_time` 이 마감 → 상세에 '마감 12.22 17:00'. 담으면 서버가 마감일을 일정의 시작일로 저장한다
  - 활동이 최대 15개까지 늘 수 있어 상세는 5개만 먼저 보여주고 '일정 N개 더 보기'
  - 활동에 **세부 일정**(`sessions`: 일차별 정전, 건물별 단수 등)이 있으면 일정 API 에서 활동이 **세부 일정마다 한 줄씩**(같은 id) 온다. 각 줄에 `buildings`·`campus_wide`·`alert_kind`
  - 그래서 일정 목록·달력의 `{#each}` key 와 중복 제거는 `id` 가 아니라 **`eventKey(e)`**(`#lib/types.ts`, 종류:id:날짜:시각:장소:건물)로 한다 — id 로 쓰면 key 중복 에러로 화면이 깨진다
  - `DELETE /me/events/{id}` 는 일정 전체(세부 일정 줄 포함)를 지운다
  - **활동 카드 버튼**: 날짜 있는 활동엔 항상 '+ 일정' / '추가됨' — 세부 일정이 있어도 '+ 일정'은 전체 담기, '추가됨'은 바로 전체 빼기 (2026-12-18~ '전체 담기' 버튼 없음)
  - **세부 일정 고르기**: 세부 일정이 2개 이상(각 줄에 `id`)이면 '선택해서 담기'(담은 뒤에는 '선택 변경') → 체크 → `POST /me/events {activity_id, session_ids}`(담았으면 서버가 줄을 바꾼다). 담은 줄은 목록에 체크 표시(`saved_session_ids`, 모르면 전체로 본다). 선택창에서 모두 해제하면 '일정에서 빼기'(DELETE). 아직 안 담았으면 팔로우한 건물이 든 줄을 미리 체크(캠퍼스맵 건물 목록을 받아 둔 경우). 실패(422)하면 공지를 다시 받는다
  - 활동 카드는 두 줄: [제목·기간·장소 | 버튼] 아래에 세부 일정 상자가 카드 전체 폭. 모바일은 세부 일정 줄을 자르지 않고 상자째 가로 스크롤(스크롤바 숨김), md 이상은 말줄임
  - **공지 목록 카드의 '일정' 버튼**: `schedule_activity_id`(대표 활동, 없으면 날짜 있는 활동이 하나뿐일 때 그 활동)가 있을 때만 (이미 담았으면 뺄 수 있게 항상). `POST /me/events {post_id}` 가 그 활동을 전체로 담는다. 스토어가 담은 활동 id 도 같이 기록해 목록과 상세 상태가 어긋나지 않는다
  - **세부 일정 이름**(`sessions[].label`, 일정의 `session_label`: '1차'·'2회차'·공연 이름): [SessionLabel](src/lib/components/SessionLabel.svelte) 작은 칩으로 덧붙인다 — 일정 제목에 합치지 않고, 없으면(건물별 일정표) 아무것도 안 그린다. 달력 칸 안에는 생략
- **공지 별표 저장**: `PUT·DELETE /posts/{id}/bookmark`, 공지 응답의 `bookmarked`, `GET /posts?bookmarked=true`. 목록·상세의 별 버튼은 [bookmarks.svelte.ts](src/lib/stores/bookmarks.svelte.ts) (누르면 바로 반영, 실패하면 되돌림)
- **대상자 필터**: `GET /posts?affiliation=staff&affiliation=grad&grade=1` (쿼리 반복, 합집합 + 대상 제한 없는 공지 포함). 재학생(`undergrad`)을 고르면 학년 칩(1~4·초과학기)
- 새 공지 묶음 알림은 `/?unread=1` 로 홈을 연다 → 홈이 로그인 확인 후 '읽지 않은 공지 보기'와 같이 '맞춤만' + '읽지 않은 공지만'을 켜고 목록으로 스크롤, 주소의 쿼리는 지운다
- 공지 대상(`target`): `affiliations`·`grades`(1~4, **5 = 초과학기**)·`statuses`(재학·휴학·졸업)·`majors`·`dorm_only`·`international_only`·`shuttle_only`
- 학식 식당 항목의 `message`(식단 없을 때 안내 — 방학 중 미운영 등)·`notice`(운영 시간 변경 등) — 학식 페이지와 홈 오늘 학식 카드에 표시
- 건물 소식(`alerts`)의 `post_id` 는 null 일 수 있다(공지 없이 등록한 공사 소식 → 링크 없이 표시), `end_date` null = 종료일 미정
- 푸시 알림이 여는 주소: `/notices/{id}`(공지 1건), `/?unread=1`(새 공지 묶음), `/schedule`(내 일정 D-day), `/map`(팔로우 건물 소식). 팔로우하면 그 건물의 새 공지와 정전·단수·인터넷·공사 소식이 알림으로 온다
- 공지에 일정을 담았는지는 목록의 `saved`(boolean)만 있어서, 담은 일정을 **취소할 때** 일정 id 를 모르면 `POST /me/events` 를 한 번 더 불러(이미 담았으면 기존 일정을 돌려준다) id 를 얻어 삭제한다 ([schedule.svelte.ts](src/lib/stores/schedule.svelte.ts))
- 시각은 UTC(`Z`), 날짜(`deadline` 등)는 KST 기준 `YYYY-MM-DD`
- 공지 AI 요약은 크롤러의 `AI_PROVIDER` 에 따라 달라진다 (`heuristic` 이면 본문 첫 줄 수준, `claude` 면 Haiku 요약)

### 이용약관·개인정보 처리방침

- 주소: `/terms`(이용약관), `/privacy`(개인정보 처리방침) — 로그인 없이 볼 수 있다. 카카오 개발자 콘솔의 '개인정보 처리방침 URL'·'서비스 이용약관 URL'에는 `{배포된 프론트 주소}/privacy`, `/terms` 를 넣는다
- 접근 경로: 로그인 화면(카카오 버튼 아래 동의 문구) · 마이 > 서비스 정보 · PC 사이드바 하단 링크. 문의 이메일은 마이와 각 문서 하단
- 내용은 [src/lib/legal/](src/lib/legal/) 의 `terms.ts`·`privacy.ts`(구조화된 문서), 운영자 이름·문의 이메일·**시행일**은 `info.ts`. 화면은 [LegalPage.svelte](src/lib/components/LegalPage.svelte)
- 법적 문서라 번역하지 않고 한국어로만 보여준다 (영어 UI 에서는 안내 문구만 영어)
- **유지 규칙**: 수집하는 정보(백엔드 `models.py`, 로컬 저장소 키), 외부 서비스(호스팅·지도·푸시·AI·로그인)가 바뀌면 `privacy.ts` 도 같이 고치고 `info.ts` 의 `EFFECTIVE`(시행일)를 갱신한다. 약관·방침 변경은 시행 7일 전(불리한 변경은 30일 전) 서비스 안에 알려야 한다고 문서에 적어 두었다
- 회원 탈퇴: 마이 > 회원 탈퇴 ([WithdrawDialog.svelte](src/lib/components/WithdrawDialog.svelte)) → 카카오 재로그인(5절 8번) → 서버가 카카오 연결 끊기 + 프로필·설정·일정·팔로우·읽음·알림 구독·알림 이력 연쇄 삭제 → 콜백에서 이 기기의 푸시 구독 해제 + 토큰 삭제. 처리방침·약관에도 '탈퇴 즉시 삭제'로 적혀 있으니, 삭제 범위가 바뀌면(백엔드 테이블 추가 등) 같이 고친다

### 배포 (Vercel, 정적 SPA)

- 백엔드 API: `https://api.suriefing.com` (HTTPS 필수 — 브라우저가 http API 호출을 막고, 웹 푸시도 HTTPS 에서만 동작)
- Vercel 프로젝트 설정: **Root Directory `frontend`**, 빌드·출력은 [vercel.json](vercel.json) 이 지정(`npm run build` → `build/`)
- Vercel 환경 변수 (Production): `PUBLIC_API_BASE_URL=https://api.suriefing.com`, `PUBLIC_USE_MOCK=false`, `PUBLIC_DEV_LOGIN=false` — 값은 **빌드 때 번들에 박히므로** 바꾸면 재배포해야 한다
- [vercel.json](vercel.json) 의 `rewrites` 가 없으면 `/auth/callback`·`/notices/8` 같은 주소를 직접 열 때 404 가 난다 (SPA fallback). 로그인 후 돌아오는 주소도 이 경로다
- 백엔드 `.env`: `CLIENT_URL=<배포된 프론트 주소>`, `CORS_ORIGINS=<배포된 프론트 주소>` (여러 개면 쉼표), `KAKAO_REDIRECT_URI=https://api.suriefing.com/auth/kakao/callback`(카카오 콘솔 Redirect URI 와 동일), `DEV_LOGIN_ENABLED=false`
- 레포가 public 이므로 `.env`·키를 커밋하지 않는다 (`.gitignore` 에 `.env` 포함)

### 백엔드 협업 메모

이 저장소에는 백엔드(`backend/`)도 들어 있어 프론트와 같이 고친다 (2026-12-07 이후). 프론트가 필요로 해서 백엔드에 추가한 것:

- 공지 읽음: `post_reads` 테이블, `PUT /posts/{id}/read`(멱등), 공지 응답의 `is_read`
- 읽지 않은 공지: `GET /posts?unread=true`, `GET /home` 의 `unread_count` (최근 `UNREAD_DAYS`=7일)
- 공지 세부 필터: `GET /posts?important=true`(긴급·필수), `for_me=true`(matches_me, 로그인 필요)
- 카카오 재인증 탈퇴: `POST /auth/kakao/withdraw` (카카오 unlink 는 사용자 토큰으로 호출 — Admin 키 불필요)
- 공지 응답의 `saved_event_id` (일정 취소 때 일정 id)
- 건물 시드를 `campus.ts` 기준(실제 좌표)으로 정리
- Windows(한국어)에서 서버 실행: `alembic.ini` ASCII 전용, `tzdata` 의존성

로컬에서 백엔드 돌리기: `backend/README.md` 의 빠른 시작. 기존 DB가 있으면 `uv run alembic upgrade head`(읽음 테이블)와 `uv run python -m suriefing.shared.seed`(건물 이름·좌표 갱신)를 다시 실행한다.

보류: '맞춤 이유'(어떤 설정과 맞는지)는 아직 필요한지 정하지 못해 `matches_me`(boolean)만 쓰고 '맞춤' 태그만 보여준다.

## 9. 미정 / 확인할 것

- [ ] '맞춤 이유' 표시 여부 — 필요하면 백엔드에 `matches` 이유 목록 추가
- [ ] 영어 사용자에게 공지 요약을 영어로도 줄 수 있는지 (현재 화면 문구만 영어, 공지·학식 데이터는 한국어 그대로)
- [ ] 배포처 (Vercel / Netlify / GitHub Pages 등) — SPA fallback 설정이 배포처마다 다름. 백엔드 HTTPS 노출·`CORS_ORIGINS` 필요
- [ ] 푸시 알림 실제 수신 확인 — 구독·서버 등록까지는 확인함 (알림 표시는 크롤러가 새 공지를 저장할 때 발송되는 것을 운영 환경에서 확인)
- [ ] 첫 로그인 온보딩 — 현재는 이용 가이드 마지막 버튼 → 마이 '내 정보' 폼
- [ ] 직접 일정 추가(제목·날짜 입력) — 백엔드 `POST /me/events` 는 지원, 프론트 화면 없음
