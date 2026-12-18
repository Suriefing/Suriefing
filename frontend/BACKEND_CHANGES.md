# 프론트 수정 사항: 세부 일정 담기 방식 변경·표시 개선 + 구글 검색 파비콘

> **이 파일은 임시 전달 문서입니다. 아래 수정을 모두 끝냈다면 이 파일을 삭제하세요.**
> 이전 문서(일정 담기 버튼 정리, 담은 세부 일정 바꾸기, 홈 읽지 않은 맞춤 공지)는 이미 반영됐으므로 여기에는 **그 위에서 바뀌는 것만** 적습니다.
> 백엔드 변경은 없습니다(`POST /me/events {activity_id[, session_ids]}`, `DELETE /me/events/{id}`, `saved_session_ids` 그대로).

## 1. 세부 일정이 여럿인 활동의 담기 버튼 (`routes/notices/[id]/+page.svelte`)

지금 동작: 담은 활동의 '추가됨'을 누르면 빼지 않고 선택창이 열린다(`onRowButton`), 세부 줄 아래에 '전체 담기'와 '선택해서 담기'가 있다('전체 담기'는 일부만 담긴 때만 보임).

바꿀 동작:
1. **'전체 담기' 버튼을 없앤다.** `addAll`, `{#if savedSessions.length < a.sessions.length}…{/if}` 블록, 번역 키 `notice.addAll` 삭제.
2. **활동 줄의 '+ 일정' 버튼이 세부 일정을 모두 담는다.** 세부 일정이 있든 없든 활동 버튼은 같은 토글이다:
   - 안 담김 → `+ 일정` 누르면 전체 담기 (`POST /me/events {activity_id}`, `session_ids` 생략 = 전체)
   - 담김 → `(체크) 추가됨` 누르면 **담은 세부 일정 전체를 일정에서 취소** (`DELETE /me/events/{saved_event_id}`)
   - `onRowButton` 의 "세부 일정을 고를 수 있고 이미 담았으면 선택창을 연다" 분기를 **삭제**하고 항상 `toggleActivity(a)` 를 호출합니다.
   - 버튼의 `aria-label` 도 담긴 상태는 항상 `notice.removeSchedule` (`notice.pickSessions` 분기 삭제).
3. **'선택해서 담기' 버튼은 그대로 항상 표시하되, 일정이 이미 담겨 있으면 이름을 '선택 변경'으로 바꾼다.**
   - 담기 전: `선택해서 담기` / 담은 뒤(`savedSessions.length > 0`): `선택 변경`. 번역 키 `notice.changeSelected: '선택 변경'` 추가(en 도).
   - 동작은 지금과 같다: 누르면 선택창이 열리고 담긴 세부 일정이 미리 체크되어 있으며, 확정하면 `POST {activity_id, session_ids}` 로 담은 줄을 바꾼다.
   - 선택창 안의 기존 확정 버튼(`addNSelected` / `changeNSelected` / `removeAllSessions`)은 건드리지 않는다.

확인: 세부 일정 5줄인 활동(#629) — `+ 일정` 한 번에 5줄이 모두 담기고 줄마다 체크, `추가됨` 을 누르면 선택창이 아니라 **즉시 전체 취소**. 담은 뒤 `선택 변경` → 담긴 줄이 체크된 선택창 → 2줄로 바꾸면 달력도 2줄. '전체 담기' 버튼은 어디에도 없다.

## 2. 세부 일정 목록 표시 (같은 파일)

### ① 모바일에서 세부 일정이 길면 좌우로 스크롤 (내용이 잘리는 문제)
- 세부 일정 목록(`<ul class="… bg-canvas …">`)과 선택창(`<fieldset>`)의 줄들만 **모바일 폭에서 가로 스크롤**되게 합니다. `md` 이상은 지금처럼 둡니다.
- 줄 안은 줄바꿈·말줄임 없이 한 줄이어야 스크롤됩니다: 줄에 `whitespace-nowrap`, 건물·장소 `<span>`(`sessionLine` 의 `min-w-0 truncate`)의 `truncate` 는 모바일에서 해제(`md:truncate`). 제목 칩·날짜는 `shrink-0` 그대로.
- **줄들을 감싼 덩어리 하나**가 함께 스크롤되게 합니다(줄마다 따로 움직이지 않음). 컨테이너에 `overflow-x-auto`, 부모(`min-w-0`)에서 **페이지 전체가 옆으로 밀리지 않게** 합니다.
- **스크롤바 UI는 숨깁니다**(필요 없음): `[scrollbar-width:none] [&::-webkit-scrollbar]:hidden`. 터치 스와이프로만 움직입니다.

### ② 세부 일정 회색 영역이 '+ 일정' 버튼 아래에서 끊기는 문제
- 지금 회색 상자(`bg-canvas`)는 활동 카드의 왼쪽 열(`min-w-0 flex-1`) 안에 있어서, 오른쪽 '+ 일정' 버튼 열 아래로는 회색이 이어지지 않습니다. 회색이 **카드의 오른쪽 끝까지 전체 폭**으로 오게 합니다.
- 버튼과 겹치지 않게 카드를 **두 줄**로 나눕니다:
  - 1줄(기존 `flex items-start gap-3`): [제목·기간·장소 | `+ 일정` 버튼]
  - 2줄: 세부 일정 상자(또는 선택창)와 `선택해서 담기`/`선택 변경` 버튼 — `<li>` 의 자식으로 **줄 전체 폭**(`w-full`)에 배치.
  즉 `{#if a.sessions.length && picking === a.id}…{:else if a.sessions.length}…{/if}` 블록을 1줄 flex 컨테이너 **밖(아래)** 으로 옮기면 됩니다.
- 좌우 여백은 카드 안쪽 여백과 맞추고, ①의 가로 스크롤은 이 전체 폭 상자에 적용합니다.

## 3. 구글 검색에서 파비콘이 안 나오는 문제 (정적 파일·`app.html`)

**확인한 사실** (운영 사이트를 직접 조회)
- 홈 `<head>` 의 아이콘 선언은 `<link rel="icon" href="/logo.svg" type="image/svg+xml">` 하나와 `apple-touch-icon`(PNG 192)뿐입니다.
- **`/favicon.ico`, `/favicon.svg`, `/favicon.png`, `/apple-touch-icon.png` 가 모두 `200 text/html`(앱 홈 화면)** 을 돌려줍니다. 없는 경로를 홈으로 보내는 SPA 폴백 때문입니다. 구글은 `<link>` 가 있어도 `/favicon.ico` 를 기본으로 확인하므로, 이미지가 아닌 응답이면 파비콘으로 쓰지 못할 수 있습니다.
- 구글 파비콘 크롤러는 SVG 를 항상 처리하지 않습니다. 가이드는 **48px 의 배수(48·96·144…) PNG 또는 ICO** 를 권장하는데, `rel="icon"` 으로 선언된 PNG 가 없습니다(192px PNG 는 `apple-touch-icon` 과 매니페스트에만 있음).
- 정상인 것: `logo.svg` 는 정사각형(40×40)이고 `image/svg+xml` 로 200, robots.txt 는 `/auth/` 만 막음, 홈 200, www·http 는 리다이렉트.

**수정**
1. **`static/favicon.ico` 추가**: 16·32·48px 를 담은 ICO(정사각형, 로고의 남색 둥근 사각형). 배포 후 `https://suriefing.com/favicon.ico` 가 `image/x-icon`(또는 `image/vnd.microsoft.icon`)으로 응답해야 합니다.
2. **PNG 아이콘 추가**: `static/favicon-48.png`(48×48), 가능하면 `favicon-96.png`, `favicon-192.png` 도(이미 있는 `logo-avatar-192.png` 로 대체 가능).
3. **`app.html` 의 `<head>`** 에 선언을 추가합니다(기존 SVG 는 유지):
   ```html
   <link rel="icon" href="/favicon.ico" sizes="48x48" />
   <link rel="icon" href="/favicon-48.png" type="image/png" sizes="48x48" />
   <link rel="icon" href="/logo.svg" type="image/svg+xml" sizes="any" />
   <link rel="apple-touch-icon" href="/logo/logo-avatar-192.png" />
   ```
   홈의 정적 HTML 에 들어 있어야 합니다(자바스크립트로 넣지 마세요).
4. 쓰지 않는 `/favicon.svg`·`/favicon.png` 는 그대로 두어도 됩니다. `/favicon.ico` 는 1번으로 실제 파일이 응답하면 해결됩니다.
5. 배포 후 **Search Console → URL 검사 → 홈(`https://suriefing.com/`) → 색인 생성 요청**. 구글은 파비콘 반영에 며칠~몇 주가 걸리고, 사이트가 아직 색인되지 않았다면 색인 뒤에야 파비콘이 나옵니다.

**확인**
- `curl -sI https://suriefing.com/favicon.ico` 가 `200` 과 이미지 `content-type` 이다(`text/html` 이 아님).
- 홈 소스에 위 `<link>` 들이 정적으로 보인다.
- Search Console 의 "라이브 URL 테스트"에서 아이콘 파일이 차단되지 않는다.

## 끝나면
위를 모두 반영했다면 **이 파일(`frontend/BACKEND_CHANGES.md`)을 삭제**하고 커밋하세요.
