# 백엔드 변경에 따른 프론트 수정 목록 (새 기능 2개 + 개선 3건 + 소식 종류 + 알림 진입)

> **이 파일은 임시 전달 문서입니다. 아래 수정을 모두 끝냈다면 이 파일(`frontend/BACKEND_CHANGES.md`)을 삭제하세요.**
> 이전 목록(활동 = 일정 하나 등)은 반영 완료되어 삭제되었고, 이번에는 새로 추가된 백엔드 기능 2개(1·2번)와 화면 개선 요청 3건(3·4·5번), 건물 소식 종류 추가(6번)입니다.
> 상세 규격은 `backend/docs/03_API명세.md` 의 `GET /posts`, 동작 설명은 `backend/docs/01_기능정의서.md` 참고.
> 아래 API 는 백엔드 `dev-backend` 에 올라가 있고, `main` 에 합쳐져 배포된 뒤에 운영에서 동작합니다.

## 1. 공지 별표 저장 + "저장한 공지만 보기"
- `PUT /posts/{id}/bookmark` — 별표 저장(여러 번 불러도 204, 로그인 필요, 없는 공지는 404).
- `DELETE /posts/{id}/bookmark` — 해제(저장 안 한 글이어도 204).
- `GET /posts` 목록과 `GET /posts/{id}` 상세 응답에 **`bookmarked`**(`true|false`, 비로그인은 `null`)가 추가됐습니다. 별표 버튼의 채움 상태는 이 값으로 그립니다.
- 저장한 공지만 보려면 `GET /posts?bookmarked=true`(로그인 필요, 비로그인은 401). 채널·검색·정렬·페이지·다른 세부 필터와 함께 쓸 수 있습니다.
- 고칠 곳(제안)
  - `src/lib/api/mappers.ts`(`bookmarked` 매핑), `src/lib/types.ts`(`Notice.bookmarked`)
  - `src/lib/api/real.ts`·`types.ts` — `addBookmark(id)` / `removeBookmark(id)`, 목록 쿼리에 `bookmarked`
  - 공지 카드·상세의 별표 버튼(낙관적 업데이트 후 실패하면 되돌리기), 홈 세부 필터에 "저장한 공지만"(로그인 사용자만)

## 2. 공지 목록 "대상자" 세부 필터
`GET /posts` 에 쿼리 2개가 추가됐습니다. **여러 개를 동시에 고를 수 있고**, 쿼리를 반복해서 붙입니다.

| 쿼리 | 값 | 의미 |
|---|---|---|
| `affiliation` | `staff`(교직원), `grad`(대학원생), `undergrad`(재학생) | 반복 가능: `?affiliation=staff&affiliation=grad` |
| `grade` | `1`~`4`, `5`(초과학기) | 반복 가능: `?grade=1&grade=3`. 재학생의 학년 |

- 고른 대상 **중 하나라도 해당하는** 공지만 나옵니다(합집합). 대상 제한이 없는 공지는 항상 포함됩니다.
- 재학생(`undergrad`)만 고르고 `grade` 를 안 주면 모든 학년, `grade` 를 주면 그 학년들 중 하나에 해당하는 공지만 나옵니다. `grade` 만 줘도 재학생을 고른 것으로 봅니다.
- 예: 교직원 + 재학생 1·2학년 → `?affiliation=staff&affiliation=undergrad&grade=1&grade=2`
- 재학생을 고르면 휴학생·졸업생 전용 공지는 빠집니다. `grade` 가 범위 밖(0, 6 등)이거나 `affiliation` 값이 틀리면 422.
- 응답의 `total` 은 필터를 적용한 전체 건수이고, 최근 N건이 아니라 **전체 공지**에서 거릅니다(`for_me` 필터도 같음).
- UI 제안: 칩 3개(교직원 / 대학원생 / 재학생) 다중 선택 + 재학생 칩을 켜면 학년 칩(1·2·3·4·초과학기) 다중 선택. 모두 해제하면 필터 없음.
- 고칠 곳(제안): `src/lib/api/real.ts`·`types.ts`(목록 쿼리에 `affiliation`, `grade` 를 반복 직렬화 — `URLSearchParams.append` 사용), 홈 세부 필터 UI, i18n(설정 화면의 소속·학년 번역 재사용 가능)

## 3. 공지 상세: 게시일 문구에서 '게시' 빼기
- 공지 상세에 `2026-11-26 (목) 게시` 로 나오는 것을 **`2026-11-26 (목)`** 만 보이게 합니다.
- 고칠 곳: `src/lib/i18n/ko.ts` 의 `'notice.posted': '{date} 게시'` → `'{date}'`. 영어(`en.ts` 의 `'Posted {date}'`)도 같은 방식으로 날짜만 보이게 할지 정하세요. 사용처는 `src/routes/notices/[id]/+page.svelte`(153행 부근) 한 곳입니다. 키를 쓰지 않게 되면 키를 지우고 날짜를 바로 출력해도 됩니다.

## 4. 캠퍼스맵 건물 소식: 종류별 색 구분
- 지금은 정전·단수·인터넷·공사·행사가 모두 같은 색(`bg-accent-soft` / `text-accent-ink`)이라 구분이 안 됩니다. **적어도 행사(`event`)와 시설 소식(`power`·`water`·`network`·`construction`)은 다른 색**이어야 하고, 가능하면 종류마다 다르게 해 주세요.
- 제안 팔레트(디자인 토큰에 맞춰 조정, 다크 모드 값도 함께): 정전 = 노랑/앰버, 단수 = 파랑, 인터넷 = 보라/회색, 공사 = 주황, 행사 = 초록(또는 브랜드색). 시설 소식 4종을 같은 계열(경고 색)로 묶고 행사만 다르게 하는 최소안도 가능합니다.
- 고칠 곳
  - `src/lib/building-alerts.ts` — 종류별 색 클래스를 돌려주는 도우미 추가(예: `alertTone(kind)`)
  - `src/routes/map/+page.svelte` — `alertChip`(159행 부근, 칩 색)과 소식 목록 항목 색
  - `src/lib/components/CampusMap.svelte` — 지도 마커의 `has-alert` 스타일과 `alerts` 라벨(`Record<string, string>` 은 문자열만 넘겨 색 정보가 없음). 건물에 여러 종류가 겹치면 가장 급한 종류(정전 → 단수 → 인터넷 → 공사 → 행사 순, `building-alerts.ts` 의 `ORDER`)의 색을 마커에 쓰고, 칩은 종류마다 따로 보여 주는 방식을 권합니다.
- 색만으로 구분하지 않도록 칩 글자(`map.alert.*`)는 그대로 유지하세요(색각 이상 접근성).

## 5. 학식: 날짜 바꿀 때 올라오는 애니메이션을 두 식당 똑같이
- 다른 날을 눌렀을 때 식당 카드가 `in:rise` 로 올라오는데, 카드마다 `delay: stagger(i, 60)` 이라 학생식당(i=0)과 교직원식당(i=1)이 시작 시점이 달라 어색합니다. **두 식당이 같은 애니메이션(같은 시작 시점)** 으로 올라오게 해 주세요.
- 고칠 곳: `src/routes/meal/+page.svelte` 의 식당 카드(`{#each cafeterias as c, i (selected + c.id)}` 안 `<section in:rise={{ delay: stagger(i, 60) }}>`) — `delay` 를 없애 같은 값으로 맞춥니다.
- 식단이 없는 식당(`meals` 가 비어 안내 문구 `message` 만 보이는 카드)도 같은 애니메이션이 적용되는지, 모바일에서 한 열로 쌓일 때도 두 카드가 같은 동작인지 확인하세요. 같은 날 다시 누르거나 주를 넘길 때(키가 같아 카드가 새로 만들어지지 않는 경우)에도 동작이 같아야 하는지 정하세요.

## 6. 건물 소식 종류 `open`(개방) 추가
- 중앙도서관의 열람실 24시간 개방, 자료실 개방, 기숙사 통금 해제처럼 **시험기간마다 반복되는 개방**을 행사(`event`)와 구분하는 새 소식 종류 **`open`** 이 추가됐습니다. 이제 소식 종류는 `power|water|network|construction|event|open` 6가지입니다.
- 응답 필드(`alerts[].kind`, 활동·일정의 `alert_kind`)에 `"open"` 이 올 수 있습니다. 기존에 `event` 로 내려가던 '개방' 소식도 `open` 으로 바뀝니다(백엔드 마이그레이션 `0008`). 기숙사 통금 해제도 건물 소식에 새로 나옵니다(기숙사 건물).
- 개방은 **팔로우 알림 대상이 아닙니다**(정전·단수·인터넷·공사만 알림). 캠퍼스맵 소식과 일정에서만 보입니다.
- 고칠 곳
  - `src/lib/types.ts` — `AlertKind` 에 `'open'` 추가(124행 부근)
  - `src/lib/api/mappers.ts` — `toAlertKind` 가 모르는 값을 버리면 `open` 이 사라지니 `'open'` 을 허용 목록에 추가
  - `src/lib/building-alerts.ts` — 정렬 우선순위 `ORDER` 에 `open` 추가(예: `['power','water','network','construction','open','event']`), 앞서 만든 종류별 색에 개방 색 추가(행사와 시설 소식과 다른 색, 예: 청록/하늘색)
  - `src/lib/i18n/ko.ts`·`en.ts` — `'map.alert.open': '개방'` / `'Open'`
  - `src/routes/map/+page.svelte`, `CampusMap.svelte` — 종류별 칩·마커 처리에 `open` 포함(기존 5종만 가정한 코드가 있으면 수정)

## 7. 알림을 누르면 홈이 '읽지 않은 공지만' 상태로 열리기
**지금 '읽지 않은 공지 보기'가 동작하는 방식**(`src/routes/+page.svelte` 의 `showUnread()`): 페이지를 옮기지 않고 홈 상태 저장소 `homeState`(`hs`)의 필터를 바꾼 뒤 스크롤합니다.
1. `hs.unread = true` 로 '읽지 않은 공지만'을 켜고, 다른 필터는 모두 끕니다(`hs.forMe = false`, `hs.important = false`, `hs.channel = null`, 검색어 비움).
2. `noticeSection.scrollIntoView({ behavior: 'smooth', block: 'start' })` 로 공지 목록 위치까지 스크롤합니다(`prefers-reduced-motion` 이면 즉시).
- 목록은 `hs` 값이 바뀌면 자동으로 다시 받아집니다(`params` → `listKey`).

**백엔드 변경**: 새 공지가 2건 이상이라 한 통으로 묶인 알림(`n개의 공지가 새로 등록됐어요`)의 이동 주소가 `/notices` 에서 **`/?unread=1`** 로 바뀌었습니다. 알림을 누르면 서비스워커(`notificationclick`)가 이 주소로 이동합니다(열린 탭이 있으면 `navigate`, 없으면 새 창). 새 공지가 1건이면 기존처럼 그 공지 상세(`/notices/{id}`)로 갑니다.

**프론트에서 할 일**: 홈이 `?unread=1` 로 열리면 `showUnread()` 와 같은 상태를 만들기
- 홈 `+page.svelte` 에서 `page.url.searchParams.get('unread') === '1'` 을 읽습니다(`$app/state` 의 `page`).
- **로그인 상태와 목록 영역이 준비된 뒤에** 한 번만 실행합니다. 알림으로 들어오면 새로 로드되어 `session` 이 아직 확인 중일 수 있으므로 `session.authed` 가 확정된 뒤(`$effect` 안에서 `session` 상태와 `noticeSection` 이 준비됐는지 확인)에 `showUnread()` 를 부릅니다. 비로그인이면 쿼리를 무시하고 일반 홈을 보여 주세요(로그인 안내는 기존 토스트 사용 가능).
- 실행한 뒤 주소에서 쿼리를 지웁니다: `goto(resolve('/'), { replaceState: true, noScroll: true, keepFocus: true })`. 그래야 새로고침하거나 뒤로 갔다 와도 같은 동작이 반복되지 않습니다.
- 스크롤은 공지 목록이 그려진 뒤여야 정확하므로, 목록 영역(`noticeSection`)이 생긴 다음 `tick()` 이나 `requestAnimationFrame` 뒤에 `scrollIntoView` 하세요.
- 확인: ① 홈을 닫은 상태에서 알림 탭 → 홈이 열리며 '읽지 않은 공지만' 활성화 + 아래로 스크롤, ② 이미 홈이 열려 있을 때 알림 탭 → 같은 상태로 전환, ③ 로그아웃 상태 → 일반 홈.
- 고칠 곳: `src/routes/+page.svelte` 한 곳(서비스워커는 수정 불필요 — payload 의 `url` 로 이동하는 기존 동작 그대로)

## 8. 건물 소식 `open`(개방): 새 공간 개방 안내는 소식이 아님
- 6번 항목의 `open` 은 **시험기간 열람실 24시간 개방, 기숙사 통금 해제처럼 한시적으로 늘려 여는 것**만입니다. "6층 동서자료실 개방 안내(8/21~)" 같은 새 공간 개방 안내는 `alert_kind` 가 null 이라 소식에 나오지 않습니다(프론트 수정은 없음).

## 정확도 참고
공지의 대상(`target`)은 AI 분석 결과라서, 과거 공지는 새 기준(`statuses`, 학년 `[4, 5]` 등)이 아직 반영되지 않은 것이 있습니다. 백엔드에서 과거 공지를 다시 분석해 반영하면 대상자 필터가 더 정확해집니다.

## 끝나면
위 1~7번을 모두 반영했다면 **이 파일을 삭제**하고 커밋하세요.
