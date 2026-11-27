# Suriefing — 수원대학교 공지 브리핑 서비스

> 수원대학교 교내 공모전 프로젝트. 이 저장소는 **프론트엔드**만 담당한다 (백엔드는 별도 팀원 담당).
> 최종 기획서가 없어 1·2주차 회의록을 바탕으로 정리한 문서다. 두 회의 내용이 다르면 **2주차를 우선**한다.

## 1. 문제 정의

수원대 홈페이지는 공지가 여러 게시판에 흩어져 있고 가독성이 낮아, 학생이 학교 돌아가는 상황을 주기적으로 확인하기 어렵다.
→ 흩어진 공지를 모아 **요약·분류·개인화**해서 보여주고, 일정 관리와 알림까지 이어지게 한다.

- 대상: 수원대학교 구성원 (학부생 중심, 교직원·대학원생·외국인 유학생 포함)

## 2. MVP 범위 — 수집 대상 공지 채널

대다수 학생에게 영향이 큰 채널부터 시작한다.

| 채널           | 비고           |
| -------------- | -------------- |
| 통합공지       | 학교 전체 공지 |
| 기숙사         | 기숙사생 대상  |
| 취업지원       |                |
| 중앙도서관     |                |
| 대출·장학 공지 |                |
| 정보전산원     |                |

크롤링·분류·LLM 요약은 백엔드가 수행하고, 프론트는 API 결과를 표시한다.

## 3. 페이지 구성 (하단 탭 메뉴 5개)

| 탭         | 경로(안)    | 주요 기능                                                                                  |
| ---------- | ----------- | ------------------------------------------------------------------------------------------ |
| 홈         | `/`         | 공지 목록 (LLM 한 줄 요약), 남은 일정 표시, 정렬(중요도순·최신순), 공지별 "일정 추가" 버튼 |
| 학식       | `/meal`     | 학식 메뉴 (데이터 출처·형태는 백엔드와 협의 필요)                                          |
| 일정       | `/schedule` | 캘린더. 공지에서 추가한 일정 + 학사 일정                                                   |
| 캠퍼스맵   | `/map`      | 캠퍼스 지도, 건물별 **팔로우** 버튼 (팔로우한 건물 관련 공지 우선 노출 등)                 |
| 유저(설정) | `/my`       | 프로필·설정 (아래 4절)                                                                     |

- 로그인 페이지/콜백 처리 화면은 탭과 별도로 둔다 (`/login` 등).
- 모바일 우선(PWA) 레이아웃. 하단 탭 바 고정.

## 4. 유저 정보 / 설정 항목

개인화(공지 필터링·중요도 판단)에 쓰인다.

- 신분: 학부생 / 교직원 / 대학원생 / 외국인 유학생
- 학적 상태: 재학 / 휴학 / 졸업
- 학년
- 전공(학과)
- ~~학점~~ — 회의록에 있었으나 용도가 불분명해 제외 (2026-11-17)
- 기숙사 거주 여부
- 언어 설정 (한국어 / 영어)

## 5. 로그인 — 카카오 OAuth (백엔드 주도 흐름)

> 1주차에는 Google OAuth였으나 2주차에 **카카오 OAuth**로 변경됨.

1. 프론트: 로그인 버튼 → `{API}/auth/login` 으로 **페이지 이동** (fetch 아님)
2. 백엔드: state 생성·저장 → 카카오 인증 페이지로 redirect
3. 카카오: 로그인/동의 → 백엔드 콜백으로 `code` + `state` 전달
4. 백엔드: state 검증 → 토큰 교환 → 사용자 정보 조회 → DB 유저 생성/조회
   → 액세스·리프레시 토큰을 **HttpOnly 쿠키**로 설정 → 프론트로 redirect
5. 프론트: `GET {API}/api/me` 호출 → 로그인 상태/프로필 표시 (최초 로그인이면 4절 정보 입력 온보딩으로)
6. 액세스 토큰 만료(401) 시: `POST {API}/auth/refresh` 호출 → 토큰 로테이션 후 원 요청 재시도

프론트 구현 규칙:

- 토큰은 프론트에서 절대 다루지 않는다 (JS에서 읽을 수 없는 HttpOnly 쿠키).
- 모든 API 요청은 `credentials: 'include'`. 프론트·API 도메인이 다르므로 백엔드 CORS(`Allow-Credentials`)·쿠키 `SameSite`/`Domain` 설정을 백엔드와 맞춰야 한다.
- 401 → refresh → 재시도 로직은 공통 API 클라이언트(`src/lib/api/`) 한 곳에서 처리한다. 동시에 여러 요청이 401을 받으면 refresh는 한 번만.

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
  - `PUBLIC_API_BASE_URL`: 백엔드 주소 / `PUBLIC_USE_MOCK`: `false`가 아니면 목업 데이터로 동작
- 링크는 `resolve('/route')`, 정적 파일은 `asset('logo.svg')` (`$app/paths`). ESLint가 resolve 없는 href를 막는다
- 서비스워커: [src/service-worker/index.ts](src/service-worker/index.ts) (전용 tsconfig 있음). `self`는 `$app/service-worker`, 파일 목록은 `$app/manifest`, `version`은 `$app/env`
- 폰트(Pretendard) CSS는 `layout.css`가 아니라 `+layout.svelte`에서 import (Tailwind `@import`로 넣으면 Windows에서 woff2 경로가 깨짐)

### 다국어 (한국어 / 영어)

- 화면 문구는 직접 쓰지 말고 `t('key')` 사용 (`import { t } from '#lib/i18n/index.svelte.ts'`). 새 문구는 [ko.ts](src/lib/i18n/ko.ts)와 [en.ts](src/lib/i18n/en.ts)에 같은 키로 추가 (en 누락 시 타입 에러)
- 날짜 표기는 `#lib/utils/date.ts` 함수(formatDayLong 등)를 쓰면 언어에 맞게 바뀐다
- 언어는 기기(localStorage)에 저장하고, 로그인 사용자는 프로필 `language`에도 저장. 저장값이 없으면 브라우저 언어
- 공지 제목·요약·학식 메뉴 등 백엔드 데이터는 번역하지 않는다

### 이용 가이드

- [GuideDialog.svelte](src/lib/components/GuideDialog.svelte): 4단계 안내. 기기당 처음 한 번 자동 표시(첫 방문, 새 기기에서 첫 가입·로그인) — localStorage `guide-seen`
- 프로필이 비어 있는 로그인 사용자(막 가입)는 마지막 버튼이 '내 정보 설정하기' → /my
- 마이 > 앱 설정 > '이용 가이드 다시 보기'

### 캠퍼스 건물 데이터

- [src/lib/campus.ts](src/lib/campus.ts): OpenStreetMap(Overpass API)에서 캠퍼스 범위의 이름 있는 건물·시설을 조회하고 지도 라벨과 대조해 정리 (2026-11-17). 캠퍼스 밖 시설(화성여객 등)은 제외
- 건물 목록은 실제 API 모드에서도 이 정적 데이터를 쓴다. `id`는 팔로우 API와 공유하므로 바꾸지 말 것
- 지도 출처 표기(© OpenStreetMap)는 지우지 않는다 (ODbL)
- 이름은 수원대 공식 캠퍼스맵 기준: OSM '체육대학' → '체육관'(id `gym`). '문화예술융합대학(아마랜스홀)'은 OSM에 이름이 없어 공식 지도의 위치·모양으로 건물(way 485980397)을 추정해 추가함 — 실제 위치 확인 필요

### 건물 층별 안내 (도면·호실)

- 원본: `static/data/suwon_campusmap/<번호_건물명>/info.json` + `도면/*.png` (수원대 홈페이지 캠퍼스맵 수집본, 파일은 수정하지 않음)
- [src/lib/floors.ts](src/lib/floors.ts): 우리 건물 id ↔ 데이터 폴더 매핑(23곳), 건물 선택 시 info.json 을 받아 층(B4…1F…RF)·호실·도면 핀으로 변환
  - 도면 위 호실 좌표는 원본 사이트 기준이라 `left - 180px` 해야 도면(960px) 좌표가 됨 (여러 도면에 겹쳐 확인)
  - 자리표시 호실(000)은 제외
- [FloorGuide.svelte](src/lib/components/FloorGuide.svelte): 층 탭 + 도면(호실 번호 핀) + 호실 목록 + 건물 내 호실 검색. 모바일 전체 화면, 태블릿·PC 큰 창
- 데이터에 도면이 없는 건물: 벨칸토아트센터·야외음악당·기숙사 (데이터 자체에 층 정보 없음)
- 서비스워커는 `/data/` 를 미리 받지 않음 (수 MB) — 열어본 건물만 캐시

## 8. 프론트 구조

```
src/
  env.ts                  환경 변수 선언
  lib/
    types.ts              도메인 타입 (⚠️ 백엔드 합의 전 임시)
    constants.ts          채널 목록
    campus.ts             캠퍼스 건물·시설 32곳 (OSM 기반 실제 좌표, 한/영 이름) — 프론트 정적 데이터
    floors.ts             건물 층별 안내 데이터 로더 (static/data/suwon_campusmap)
    i18n/                 ko.ts(기준)·en.ts 사전 + t() 함수
    api/client.ts         fetch 래퍼 — credentials:include, 401 → refresh(중복 방지) → 재시도
    api/index.ts          API 함수. PUBLIC_USE_MOCK 이면 mock 으로 교체
    mock/                 목업 API·데이터 (날짜는 오늘 기준 상대값, localStorage 저장)
    stores/*.svelte.ts    전역 상태 (runes 클래스): session, schedule, app(테마·PWA 설치), toast
    components/           Sidebar(태블릿 레일/PC), BottomNav(모바일), NoticeItem, CampusMap(Leaflet) 등
  routes/
    /                     홈 (브리핑 카드, 다가오는 일정, 공지 목록·정렬·채널 필터 / PC 우측 패널)
    /notices/[id]         공지 상세 (AI 요약, 원문 링크, 일정 추가)
    /meal /schedule /map /my /login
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

### 백엔드 API 가정 (임시 — 합의 필요)

| 용도                 | 요청                                                                                  |
| -------------------- | ------------------------------------------------------------------------------------- |
| 로그인 시작          | `GET /auth/login` (페이지 이동)                                                       |
| 토큰 갱신 / 로그아웃 | `POST /auth/refresh`, `POST /auth/logout`                                             |
| 내 정보              | `GET /api/me` (401 = 비로그인), `PUT /api/me/profile`                                 |
| 건물 팔로우          | `PUT` / `DELETE /api/me/follows/:buildingId`                                          |
| 공지                 | `GET /api/notices?sort=importance\|latest\|deadline&channel=`, `GET /api/notices/:id` |
| 공지 읽음 처리       | `PUT /api/notices/:id/read` (로그인 사용자, 상세 진입 시 호출)                        |
| 일정                 | `GET /api/events`, `POST /api/events`, `DELETE /api/events/:id`                       |
| 학식                 | `GET /api/meals?date=YYYY-MM-DD`                                                      |
| 푸시 payload         | `{ title, body, url }`                                                                |

응답 형태는 [src/lib/types.ts](src/lib/types.ts) 기준.

공지 응답에 서버가 채워줄 필드 (로그인 사용자 기준):

- `read: boolean` — 읽음 여부. 읽은 공지는 목록에서 제목·요약이 한 단계 흐리게 표시됨
- `matches: MatchReason[]` — 유저 설정과 맞는 이유(`dorm` `grade` `status` `major` `international` `building`). 하나라도 있으면 목록에 '맞춤' 태그, 상세에 이유 표시. 매칭 규칙은 백엔드가 정함 (목업은 단순 규칙으로 흉내)
- `sort=deadline` — 아직 안 지난 마감이 가까운 순, 마감 없음·지난 마감은 뒤로(그 안에서 최신순)

## 9. 미정 / 백엔드와 확인할 것

- [ ] API 도메인, 엔드포인트 목록과 응답 스키마 (공지, 일정, 학식, 건물, 유저)
- [ ] 공지 "중요도" 기준과 값 형태 (점수? 등급?)
- [ ] 학식 데이터 출처
- [ ] 일정 추가 — 서비스 자체 캘린더에만 저장? 외부 캘린더(구글 등) 연동?
- [ ] 건물 팔로우 시 실제 동작 (해당 건물 공지 알림?)
- [ ] 푸시 알림 조건 (어떤 공지를 누구에게)
- [ ] 캠퍼스맵 방식 — 지도 API(카카오맵 등) 위에 표시 vs 자체 일러스트 지도
- [ ] 배포처 (Vercel / Netlify / GitHub Pages 등) — SPA fallback 설정이 배포처마다 다름
- [ ] 영어 사용자에게 공지 요약을 영어로도 줄 수 있는지 (현재 화면 문구만 영어, 공지·학식 데이터는 한국어 그대로)
- [ ] 비로그인 사용자도 공지 열람 가능한지 (현재 프론트는 열람 가능, 일정·팔로우만 로그인 필요로 구현)
- [ ] 백엔드도 건물 id 를 `src/lib/campus.ts` 의 id 로 맞추기 (공지 ↔ 건물 연결, 팔로우)
- [ ] 푸시 구독용 VAPID 공개키 + 구독 정보 전송 API (현재 알림 권한 요청까지만 구현)
- [ ] 첫 로그인 온보딩 — 현재는 마이 페이지 '내 정보' 폼으로 대신함
