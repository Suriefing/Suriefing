# 프론트 수정 사항: 캠퍼스맵에서 선택한 건물을 다시 누르면 선택 해제

> **이 파일은 임시 전달 문서입니다. 아래 수정을 모두 끝냈다면 이 파일을 삭제하세요.**
> 대상: 캠퍼스맵 페이지(건물 마커/건물 목록을 클릭해 선택하는 부분). 파일 위치는 직접 찾아 주세요(건물 선택 상태를 들고 있는 곳).

## 1. 현재 동작과 문제
- 지도에서 건물을 클릭하면 그 건물이 **선택(포커스)** 되고, 건물 정보(관련 공지·활동·소식)가 표시됩니다.
- 이미 선택된 건물을 **다시 클릭해도 그대로** 선택 상태로 남습니다.
- 그래서 "아무 건물도 선택하지 않은 처음 상태"로 돌아갈 방법이 없습니다.

## 2. 바꿀 동작 (토글)
| 클릭한 건물 | 현재 선택 | 동작 |
|---|---|---|
| A | 없음 | A 선택 |
| B | A | B로 **선택 변경** (기존과 동일) |
| **A** | **A** | **선택 해제 → 아무 건물도 선택하지 않은 상태** |

- "선택 해제"는 선택 상태를 `null`(또는 선택 없음 값)로 되돌리는 것입니다.
- 해제되면 **선택 건물에 딸린 UI가 모두 원래 상태로** 돌아가야 합니다: 건물 정보 패널/시트 닫기, 마커 강조 제거, 지도 확대·이동으로 포커스했다면 기본 시점으로 되돌릴지 여부는 아래 3번 참고.

## 3. 확인할 점
- **마커와 건물 목록 양쪽**에서 같은 규칙이 적용되어야 합니다(둘 다 건물을 선택할 수 있다면).
- **지도 시점**: 선택할 때 지도를 건물로 확대·이동했다면, 해제할 때 원래 시점으로 되돌리는 것은 필수는 아닙니다. 그대로 두어도 되고, 되돌린다면 이전 시점을 저장해 둬야 합니다. 기본은 **시점 유지**를 권장합니다(갑자기 화면이 움직이면 어색함).
- **상태 유지**: 홈처럼 나갔다 들어와도 지도 상태를 유지하도록 이미 저장하고 있다면, 해제 상태(선택 없음)도 그대로 저장·복원되어야 합니다. 해제했는데 돌아오면 다시 선택돼 있으면 안 됩니다.
- **URL/쿼리로 건물을 지정**하는 경우(알림 클릭 등)가 있다면, 해제 시 그 값도 제거해 새로고침해도 다시 선택되지 않게 하세요.
- 건물 정보 패널 안의 **공지·활동 링크를 눌렀을 때**는 해제가 아니라 기존 동작(이동)을 유지합니다. 해제는 "같은 건물 마커/목록 항목을 다시 누를 때"만 해당합니다.
- 접근성: 선택된 건물 버튼에 `aria-pressed`(선택 시 `true`)를 주면 토글 상태가 전달됩니다.

## 4. 구현 가이드 (예시)
```ts
function onBuildingClick(id: string) {
  // 같은 건물을 다시 누르면 해제, 아니면 선택
  selectedBuildingId = selectedBuildingId === id ? null : id;
}
```
- 선택 상태를 저장하는 곳(스토어/`homeState` 같은 상태 객체)이 있다면 같은 변수를 바꾸세요. 새 상태를 만들 필요는 없습니다.
- `selectedBuildingId`가 `null`일 때의 화면(안내 문구, 패널 닫힘)이 이미 있으면 그대로 쓰면 됩니다. 없다면 "건물을 선택하면 소식이 표시됩니다" 같은 빈 상태를 확인하세요.

## 5. 백엔드
- 변경 없음. 건물 데이터 API는 그대로입니다.

---

# 프론트 수정 사항 2: 활동이 하나뿐인 공지도 하단 '일정에 추가' 버튼 보이기

> 대상 파일: `frontend/src/routes/notices/[id]/+page.svelte`, `frontend/src/lib/types.ts`, `frontend/src/lib/api/mappers.ts`, (필요하면) `frontend/src/lib/schedule-actions.ts`·`stores/schedule.svelte.ts`
> **백엔드 변경이 먼저 배포되어야 새 필드가 내려옵니다.** 배포 전에는 필드가 없으므로 아래 조건이 거짓이 되어 기존 동작 그대로입니다.

## 1. 무엇이 문제인가
- 공지 상세 하단의 **'일정에 추가'(공지 단위) 버튼**은 지금 `!activities.length && (notice.deadline || added)` 일 때만 보입니다. 활동이 하나라도 있으면 숨겨집니다.
- 그래서 **활동이 하나뿐인 공지**(예: 행사 하나만 안내한 학술대회 공지 — `/notices/582`)는 마감일이 없어서 하단 버튼이 없고, 활동 줄의 작은 `+ 추가` 버튼만 남습니다.
- 용어: **활동 줄 버튼** = 공지의 '활동별 일정' 목록에서 각 활동 오른쪽에 있는 작은 `+ 추가`/`✓ 추가됨` 버튼(`toggleActivitySchedule`). **하단 버튼** = 화면 아래 큰 `일정에 추가` 버튼(`toggleNoticeSchedule`).
- 바라는 동작: 활동이 하나뿐이면 신청이 아니어도 하단 버튼이 보이고, 누르면 그 활동이 일정에 담긴다.

## 2. 백엔드가 바꾼 것
- 공지 응답(목록·상세)에 **`schedule_activity_id`** 가 추가되었습니다. 하단 버튼이 담는 활동의 id입니다.
  - 대표 활동(`activities[].is_primary`)이 있으면 그 활동.
  - 없으면 날짜가 있는 활동이 **정확히 하나**일 때 그 활동.
  - 활동이 없거나 여럿(뉴스레터 등)이고 대표 활동이 없으면 **`null`**.
- `POST /me/events {post_id}` 는 이 활동을 담습니다(= `{activity_id}` 로 담은 것과 같은 일정이라 두 번 담기지 않습니다). 응답 일정의 `activity_id` 가 채워집니다.
- 공지의 `saved`·`saved_event_id` 는 **공지 단위로 담은 일정** 또는 **이 활동을 담은 일정**이 있을 때만 채워집니다(다른 활동만 담았으면 `false`).
- 마감일(`deadline`)은 바뀌지 않습니다. 행사만 있는 공지는 계속 `deadline: null` 입니다.

## 3. 프론트 수정
### 3-1. 타입·매핑
- `Notice` 타입에 `scheduleActivityId?: string | null` 을 추가하고(활동 `id` 와 같은 형식으로 — 활동 id 를 문자열로 바꿔 쓰고 있으면 `String(...)`), `mappers.ts` 에서 `schedule_activity_id` 를 매핑합니다.

### 3-2. 하단 버튼 보이는 조건 (`notices/[id]/+page.svelte`)
```svelte
const scheduleActivity = $derived(
  notice?.activities?.find((a) => a.id === notice.scheduleActivityId)
);
```
- 기존 `{#if !activities.length && (notice.deadline || added)}` 를 다음으로 바꿉니다.
```svelte
{#if scheduleActivity || (!activities.length && notice.deadline) || added}
```
  - 활동이 여럿이고 대표 활동이 없는 공지는 지금처럼 하단 버튼이 없습니다.
  - `added` 는 이미 담은 일정을 뺄 수 있게 남겨 둡니다(공지 단위로 담은 예전 일정 포함).

### 3-3. 담김 상태와 클릭 동작을 맞추기 (중요)
스토어가 '공지로 담음'(`#saved`)과 '활동으로 담음'(`#savedActivities`)을 따로 관리해서, 하단 버튼으로 담아도 활동 줄 버튼은 새로고침 전까지 '추가됨'으로 안 바뀔 수 있습니다. 하단 버튼이 담는 대상이 활동이므로 **활동 쪽 상태를 기준으로** 합니다.
```ts
// 하단 버튼이 담는 활동이 있으면 그 활동의 상태로, 없으면 지금처럼 공지 상태로
const added = $derived(
  scheduleActivity ? schedule.isActivitySaved(scheduleActivity) : notice ? schedule.isSaved(notice) : false
);
```
```svelte
onclick={() => {
  if (!notice) return;
  if (scheduleActivity) toggleActivitySchedule(scheduleActivity);   // 활동 줄 버튼과 같은 동작·같은 상태
  else toggleNoticeSchedule(notice);
}}
```
- 이렇게 하면 하단 버튼과 활동 줄 버튼이 같은 상태를 보고 같이 바뀝니다.
- 예전에 **공지 단위로 담아 둔 일정**이 있는 공지(`notice.saved` 가 `true` 인데 `scheduleActivity.saved` 는 `false`)는 드물지만 존재합니다. 이 경우 하단 버튼이 '추가됨'으로 보이지 않고 한 번 더 누르면 활동이 또 담길 수 있어서, 위 `added` 를 `schedule.isActivitySaved(scheduleActivity) || (notice.saved && !scheduleActivity.saved)` 로 두고, 이때 누르면 `toggleNoticeSchedule(notice)` 로 예전 일정을 뺄 수 있게 하는 것이 안전합니다(선택).

### 3-4. 활동이 하나뿐일 때 활동 줄 버튼은 숨기기 (권장)
같은 활동을 가리키는 버튼이 하단과 활동 줄에 둘 다 있으면 중복이라 어색합니다. 활동이 하나뿐이고 그 활동이 하단 버튼의 대상이면 **활동 줄 버튼을 숨기세요**.
```svelte
{#if dated && !(activities.length === 1 && a.id === notice.scheduleActivityId)}
  <!-- 기존 활동 줄 버튼 -->
{/if}
```
- 활동이 여럿인 공지(대표 활동이 있는 경우 포함)는 활동 줄 버튼을 그대로 둡니다.
- 둘 다 두는 것도 동작에는 문제 없습니다(3-3 을 지켰다면 상태가 같이 바뀝니다). 디자인 판단에 맞추세요.

## 4. 확인 방법
1. **활동 하나, 마감일 없음**(예: 행사 하나만 안내한 공지): 하단 `일정에 추가` 버튼이 보이고, 누르면 그 활동이 일정에 들어가며 버튼이 '일정에 추가됨'으로 바뀐다. 다시 누르면 빠진다. 일정 탭에 활동 제목·날짜·시각·장소로 보인다.
2. **활동 여럿 + 대표 활동**(신청 → 발표 → 납부): 하단 버튼이 신청 활동을 담고, 그 활동의 줄 버튼도 같이 '추가됨'으로 바뀐다(새로고침 없이).
3. **활동 여럿, 대표 활동 없음**(뉴스레터): 하단 버튼이 없고 활동 줄 버튼만 있다.
4. **활동 없음 + 마감일**: 지금처럼 하단 버튼이 마감일로 담는다.
5. 비로그인 상태에서 누르면 기존처럼 로그인 안내 토스트가 나온다.

## 5. 백엔드
- 변경은 위 2번이 전부이고, 프롬프트·DB 구조는 바뀌지 않았습니다.

---

# 프론트 수정 사항 3: 세부 일정이 2개 이상인 활동은 '전체 담기' / '선택한 일정만 담기'

> 대상 파일: `frontend/src/routes/notices/[id]/+page.svelte`(활동 카드), `frontend/src/lib/api/types.ts`·`real.ts`·`mock/index.ts`(`saveActivity`), `frontend/src/lib/stores/schedule.svelte.ts`(`toggleActivity`), `frontend/src/lib/schedule-actions.ts`, `frontend/src/lib/types.ts`·`api/mappers.ts`, `i18n/ko.ts`·`en.ts`
> **백엔드 변경이 먼저 배포되어야 합니다.** 배포 전에는 `sessions[].id` 가 없으므로 아래 선택 UI 를 띄우지 마세요(`id` 가 없으면 기존처럼 한 버튼).

## 1. 무엇이 문제인가
- 건물별 단수·정전처럼 **활동 하나에 세부 일정(`sessions`)이 여러 줄** 붙은 공지(예: `/notices/629` 물탱크 청소, 줄 5개)는 활동을 담으면 **줄 전체가 일정에 들어갑니다.** 내 건물이 아닌 줄도 달력에 섞여 들어옵니다.
- 활동 카드에서 **전체를 담을지, 필요한 줄만 고를지** 선택하게 합니다.

## 2. 백엔드가 바꾼 것
- 활동의 `sessions[]` 각 항목에 **`id`** 가 추가되었습니다(공지 응답).
- `POST /me/events` 에 선택 항목 **`session_ids: number[]`** 가 추가되었습니다.
  - `{ "activity_id": 5 }` → 지금처럼 세부 일정 **전체**를 담습니다.
  - `{ "activity_id": 5, "session_ids": [11, 13] }` → 그 **세부 일정만** 담습니다. 일정의 기간은 고른 줄의 가장 이른 날~가장 늦은 날이고, 달력에는 고른 줄만 나옵니다.
  - **422**: 그 활동의 세부 일정이 아닌 id, 빈 배열, 세부 일정이 없는 활동에 `session_ids` 를 보낸 경우.
  - 같은 활동은 한 번만 담깁니다. **이미 담은 활동에 다시 보내면 기존 일정이 그대로 돌아옵니다(고른 줄이 바뀌지 않음).** 고른 줄을 바꾸려면 일정을 삭제하고 다시 담아야 합니다.
- 일정 응답(`EventOut`)은 세부 일정이 있으면 줄마다 한 행으로 내려오는 기존 방식 그대로입니다.

## 3. 프론트 수정
### 3-1. 타입·API
- `ActivitySession` 에 `id: string`(활동 id 와 같은 형식)을 추가하고 `mappers.ts` 에서 `sessions[].id` 를 매핑합니다.
- `saveActivity(activityId, sessionIds?: string[])` 로 확장해서 `session_ids` 를 숫자 배열로 보냅니다(생략하면 보내지 않음). 목(mock)도 같은 시그니처로 맞춥니다.
- `schedule.toggleActivity(activity, sessionIds?)` 와 `toggleActivitySchedule(activity, sessionIds?)` 도 선택 인자를 받아 그대로 넘깁니다. 담은 상태(`#savedActivities`)는 활동 단위라 바뀌지 않습니다.

### 3-2. 활동 카드 버튼 (`notices/[id]/+page.svelte`)
- **세부 일정이 0~1개인 활동**: 지금과 같은 `+ 추가` 버튼 하나입니다.
- **세부 일정이 2개 이상이고 아직 안 담은 활동**: 버튼을 둘로 나눕니다.
  - **`전체 담기`**: 바로 `toggleActivitySchedule(a)` (`session_ids` 없음).
  - **`선택해서 담기`**: 카드 아래로 세부 일정 목록을 펼칩니다. 줄마다 체크박스와 `날짜(기간)·건물·장소` 를 보여 주고(`periodAt`, `sessionPlace` 재사용), 하단에 **`선택한 N개 담기`** 버튼을 둡니다. N 이 0이면 비활성화합니다. 누르면 `toggleActivitySchedule(a, 선택한 id들)`.
    - 팔로우한 건물이 들어 있는 줄을 **미리 체크**해 두면 편합니다(`ActivitySession.buildings` 와 `followed` 건물 비교, 선택 사항).
- **이미 담은 활동**: 지금처럼 `✓ 추가됨` 한 버튼이고, 누르면 일정이 빠집니다(선택 UI 는 띄우지 않습니다). 어떤 줄이 담겼는지까지는 응답에 없으니, 바꾸려면 빼고 다시 담도록 두면 됩니다.
- 하단 버튼(`schedule_activity_id` 의 활동)이 세부 일정 2개 이상인 활동을 가리키면 **전체 담기**로 두거나, 활동 카드로 스크롤해 선택을 유도해도 됩니다(전체 담기가 가장 단순).
- 문구는 `i18n` 에 새로 만드세요(예: `notice.addAll`=`전체 담기`, `notice.addSelected`=`선택해서 담기`, `notice.addNSelected`=`선택한 {n}개 담기`).

### 3-3. 오류 처리
- 422 가 오면(목록이 오래되어 세부 일정이 바뀐 경우 등) 기존 `retryLater` 토스트를 쓰고 공지를 다시 불러오면 됩니다.

## 4. 확인 방법
1. `/notices/629`(세부 일정 5줄): 활동 카드에 `전체 담기`·`선택해서 담기` 두 버튼이 보인다.
2. `전체 담기` → 달력에 5줄이 들어간다.
3. 일정에서 삭제 후 `선택해서 담기` → 2개만 체크하고 담으면 달력에 그 2줄만 보인다. 0개일 때는 담기 버튼이 비활성화된다.
4. 담은 뒤 활동 카드는 `✓ 추가됨`이고, 누르면 빠진다.
5. 세부 일정이 없거나 하나뿐인 활동은 기존 `+ 추가` 한 버튼이다.

---

# 프론트 수정 사항 4: 홈 '저장한 공지만' 버튼을 '맞춤만 · 중요/긴급만 · 읽지 않은 공지만'과 같은 줄에 두기

> 대상 파일: `frontend/src/routes/+page.svelte` (백엔드 변경 없음)

## 1. 현재 모습과 문제
세부필터 아이콘을 눌러 펼치면 '저장한 공지만'이 **다른 필터 버튼들 아래 줄**에 따로 나옵니다.
```
[ 🔍 검색어 입력                      ✕ ] [⚙]
[전체][통합공지][대출·장학] ...
+ 맞춤만  + 중요·긴급만  + 읽지 않은 공지만
+ 저장한 공지만                                  ← 지금: 아래 줄에 따로
대상  + 교직원  + 대학원생  + 재학생
```
원인: 코드에서 '저장한 공지만'이 `{#if hs.filterOpen}` 안의 **별도 `<div class="mt-1.5 flex flex-wrap gap-1.5">`** 로 감싸여 있어서, 위쪽 '세부 필터' 줄(`role="group" aria-label={t('home.detailFilter')}`)과 다른 줄이 됩니다.

## 2. 바꿀 모습
```
펼침(⚙ 를 눌렀을 때)
+ 맞춤만  + 중요·긴급만  + 읽지 않은 공지만  + 저장한 공지만   ← 같은 줄(좁으면 자연스럽게 줄바꿈)
대상  + 교직원  + 대학원생  + 재학생
```
- 접힌 상태는 그대로입니다(`+ 맞춤만  + 중요·긴급만  + 읽지 않은 공지만`).
- '저장한 공지만'은 **맨 오른쪽(읽지 않은 공지만 다음)** 에 둡니다.
- 모바일(360px)처럼 좁아서 한 줄에 다 안 들어가면 기존 `flex-wrap` 으로 자연스럽게 다음 줄로 넘어갑니다. 따로 처리할 필요 없습니다.

## 3. 구현 가이드
1. **'저장한 공지만'을 위쪽 세부 필터 줄 안으로 옮깁니다.** 맞춤만·중요·읽지 않은 공지만을 그리는 `<div class="mt-2 flex flex-wrap gap-1.5" role="group" aria-label={t('home.detailFilter')}>` 안, 세 번째 버튼 뒤에 `{#if hs.filterOpen}` 로 감싸 넣습니다.
```svelte
<div class="mt-2 flex flex-wrap gap-1.5" role="group" aria-label={t('home.detailFilter')}>
  {@render toggle(hs.forMe && session.authed, t('home.onlyForMe'), toggleForMe)}
  {@render toggle(hs.important, t('home.onlyImportant'), () => (hs.important = !hs.important))}
  {@render toggle(hs.unread && session.authed, t('home.onlyUnread'), toggleUnread)}
  {#if hs.filterOpen}
    {@render toggle(hs.bookmarked && session.authed, t('home.onlyBookmarked'), toggleBookmarked)}
  {/if}
</div>
```
2. **아래쪽 `{#if hs.filterOpen} <div id="home-extra-filters" ...>` 안에 있던 '저장한 공지만' 전용 `<div class="mt-1.5 flex flex-wrap gap-1.5"> … </div>` 는 삭제합니다.** 그 아래의 **대상(교직원·대학원생·재학생) 줄과 학년 줄은 그대로** 둡니다.
3. **접근성**: 세부필터 아이콘 버튼의 `aria-controls="home-extra-filters"` 는 이제 대상 영역만 가리킵니다. 저장한 공지만 버튼이 위 줄로 갔으므로, 아이콘 버튼의 `aria-controls` 에 위쪽 줄 id 도 함께 적고(예: 위쪽 세부 필터 줄에 `id="home-detail-filters"` 를 주고 `aria-controls="home-detail-filters home-extra-filters"`), 아니면 그대로 두어도 동작에는 문제 없습니다(선택).
4. **애니메이션**: 아래쪽 영역은 `transition:reveal`(높이 펼침)을 쓰는데, 같은 줄에서 나타나는 버튼 하나에는 높이 전환이 어울리지 않습니다. 버튼에는 전환을 주지 않거나 짧은 `fade` 만 쓰세요(`prefers-reduced-motion` 이면 끔). 대상 영역의 `reveal` 은 그대로입니다.
5. 켜짐 표시·로그인 안내 토스트(`toggleBookmarked`)·숨겨진 필터 개수 배지(`hiddenFilterCount`)는 **전혀 바뀌지 않습니다.** 버튼 위치만 옮기는 변경입니다.

## 4. 확인 방법
1. ⚙ 를 누르기 전: 한 줄에 `맞춤만 · 중요·긴급만 · 읽지 않은 공지만` 만 보인다.
2. ⚙ 를 누르면: **같은 줄**에 `저장한 공지만` 이 이어서 나타나고, 그 아래 줄에 `대상 …` 이 나온다(저장한 공지만 단독 줄이 없다).
3. 360px 폭에서 줄이 넘치면 `저장한 공지만` 이 다음 줄 앞으로 자연스럽게 넘어간다.
4. 저장한 공지만을 켜고 ⚙ 를 닫으면 배지 숫자(1)가 그대로 보이고 목록 필터도 유지된다. 비로그인에서 누르면 기존처럼 로그인 안내 토스트가 나온다.

---

# 프론트 수정 사항 5: 세부 일정의 제목(`label`)을 작게 덧붙여 보여 주기

> 대상 파일: `frontend/src/routes/notices/[id]/+page.svelte`(세부 일정 목록), `frontend/src/routes/schedule/+page.svelte`·`frontend/src/lib/components/UpcomingList.svelte`(일정 줄), `frontend/src/lib/types.ts`, `frontend/src/lib/api/mappers.ts`, (수정 사항 3 의 선택 담기 목록)
> **백엔드 배포 후에 값이 내려옵니다.** 배포 전·재분석 전 공지는 값이 없으므로 **아무것도 보이지 않는 것이 정상**입니다(기존 화면과 같음).

## 1. 무엇이 추가되나
활동 하나에 세부 일정(`sessions`)이 여러 줄 붙은 공지에서, **줄마다 구분 이름**을 새로 내려 줍니다.

| 예 | 세부 일정 제목(`label`) |
|---|---|
| 오토캐드 기초특강 (7/6~7/10, 8/10~8/14) | `1차`, `2차` |
| 멘토 사전 간담회 (여러 날 반복) | `1차`, `2차`, `3차` … |
| 버크만 진단 (본문이 회차로 적음) | `1회차` … `6회차` |
| 추계정기연주회 (줄마다 다른 공연) | `솔로·앙상블 콘서트`, `국악실내악 발표회` … |
| 반도체 공정교육 | `A클래스`, `B클래스` … |
| **건물별 석면조사·단수·정전 일정표** | **없음(`null`)** — 건물 목록과 날짜만으로 충분 |

- 제목이 필요하지 않은 줄(건물별 일정표, 일정만으로 설명이 되는 줄)은 `null` 입니다. `null` 이면 **아무것도 그리지 않습니다.**

## 2. 백엔드가 바꾼 것
- 공지 응답의 `activities[].sessions[]` 에 **`label`** (문자열 또는 `null`).
- 일정 응답(`/schedule/month`, `/schedule/upcoming`, `/home` 의 다가오는 일정, `POST /me/events`)에 **`session_label`** (문자열 또는 `null`). 세부 일정이 있는 일정은 줄마다 한 행으로 내려오는데, 그 행이 어느 줄인지 구분하는 값입니다.
- **일정(활동)의 `title` 은 그대로**입니다. `session_label` 은 줄마다 따로 붙는 보조 제목입니다.

## 3. 프론트 수정
### 3-1. 타입·매핑
- `ActivitySession` 에 `label?: string`, `ScheduleEvent` 에 `sessionLabel?: string` 을 추가하고 `mappers.ts` 에서 `label`/`session_label` 을 매핑합니다(`null` 은 `undefined`).

### 3-2. 디자인 원칙 — 일반 일정의 제목 표시는 바꾸지 않는다
- **지금 일정 제목(`title`)을 그리는 방식·크기·위치는 그대로 둡니다.** 제목에 라벨을 이어 붙이지 마세요(`"오토캐드 기초특강 1차"` 로 합치지 않기).
- 세부 일정 제목은 **작은 보조 표시**(칩 또는 작은 글씨)로 **덧붙입니다.** 일반 일정 제목보다 확실히 작고 약해야 합니다.
- 권장 스타일(기존 토큰 사용): `rounded bg-subtle px-1.5 py-px text-[11px] font-semibold text-fg-3`, 최대 폭을 주고 넘치면 말줄임(`max-w-[9rem] truncate`). 라벨은 최대 30자입니다.

### 3-3. 어디에 붙이나
1. **공지 상세 > 활동 카드의 세부 일정 목록** (`notices/[id]/+page.svelte`, `{#each a.sessions as x}` 안의 `<li>`): 지금은 `날짜(기간·시각)` + `장소(건물)` 한 줄입니다. 그 줄 **맨 앞**에 라벨 칩을 넣습니다.
```svelte
<li class="flex gap-2 text-[12.5px] text-fg-2 tabular">
  {#if x.label}
    <span class="shrink-0 rounded bg-subtle px-1.5 py-px text-[11px] font-semibold text-fg-3">{x.label}</span>
  {/if}
  <span class="shrink-0">{periodAt(x.startDate, x.endDate, x.startTime, x.endTime)}</span>
  <span class="min-w-0 truncate text-fg-3">{sessionPlace(x)}</span>
</li>
```
2. **선택해서 담기 목록**(수정 사항 3): 체크박스 줄에도 같은 칩을 `날짜` 앞에 둡니다. 어느 차수인지 보고 고르게 하는 용도라서 여기가 가장 필요합니다.
3. **일정 탭의 목록 줄** (`schedule/+page.svelte` 의 `{e.title}` 줄)과 **홈 '다가오는 일정'**(`UpcomingList.svelte`): `{e.title}` 바로 **뒤에** 같은 칩을 붙입니다(제목은 그대로, 칩만 추가).
```svelte
<p class="flex min-w-0 items-center gap-1.5">
  <span class="truncate text-[14.5px] font-semibold">{e.title}</span>
  {#if e.sessionLabel}
    <span class="shrink-0 rounded bg-subtle px-1.5 py-px text-[11px] font-semibold text-fg-3">{e.sessionLabel}</span>
  {/if}
</p>
```
   - 같은 일정이 줄마다 한 행씩 나오므로(예: 오토캐드 1차 / 2차 두 행) 이 칩으로 두 행이 구분됩니다.
   - 제목이 길어 한 줄에 안 들어가면 제목이 먼저 말줄임되고 칩은 항상 보이게(`shrink-0`) 합니다.
4. **월간 달력의 칸 안 칩**(`b.event.title`)은 공간이 좁으니 **그대로 두세요**(라벨 표시 생략).

### 3-4. 하지 말 것
- 일정 제목(`title`)에 라벨을 합치거나, 라벨이 없는 일정에 빈 칩·구분선을 그리지 않습니다.
- 라벨이 `null` 인 건물별 일정표(석면조사·단수·정전)의 화면은 **지금과 완전히 같아야** 합니다.
- 세부 일정이 없는 일반 일정(대부분의 활동)은 이번 변경의 영향을 받지 않습니다.

## 4. 확인 방법
1. `/notices/682`(6월 뉴스레터): '오토캐드 기초특강' 세부 일정 두 줄 앞에 `1차`, `2차` 칩이 보이고, 다른 활동의 세부 일정은 각자의 구분 이름이 보인다(재분석 후).
2. `/notices/575`: 멘토 사전 간담회에 `1차`…, 최종 리허설에 `1차`, `2차`.
3. `/notices/111`: `1회차` … `6회차`. `/notices/479`: 줄마다 공연 이름.
4. `/notices/212`, `/notices/629`(건물별 일정표): **칩이 전혀 없고** 화면이 이전과 같다.
5. 오토캐드를 일정에 담으면 일정 탭·홈 '다가오는 일정'에서 같은 제목의 두 행에 `1차`/`2차` 칩이 각각 붙는다. 제목 글자 크기·위치는 이전과 같다.
6. 라벨이 없는 일반 일정과 학사일정의 줄은 이전과 같다.

## 5. 백엔드
- 변경 완료(DB 마이그레이션 0011, 프롬프트, API). 프론트에서 더 필요한 백엔드 작업은 없습니다.

---

# 프론트 수정 사항 6: 층별 안내 — 미래혁신관 도면에서 호실 라벨의 세로 위치가 위로 쏠림

> 대상 파일: `frontend/src/lib/components/FloorGuide.svelte`, (주석) `frontend/src/lib/floors.ts`
> 이번 항목은 **미래혁신관 세로 위치 공식만** 고칩니다. 라벨 크기·겹침 문제는 따로 협의 중이라 이번 변경에 포함하지 않습니다. `static/data/suwon_campusmap/**` 데이터는 손대지 않습니다.

## 1. 문제
미래혁신관 도면에서 라벨의 **세로 위치**가 실제 호실보다 위로 쏠려서, 건물 밖이나 벽 위에 찍히는 라벨이 많습니다.
- 원인: 도면 이미지 132장 중 121장은 폭이 960px 인데, **미래혁신관 도면 11장만 폭이 960이 아닙니다.**

| 층 | 도면 크기(가로×세로) | 960 기준 배율(960÷폭) |
|---|---|---|
| 1층 | 1399×1123 | 0.686 |
| 2층 | 1412×1063 | 0.680 |
| 3층 | 1227×843 | 0.782 |
| 4~8층 | 1278×864 | 0.751 |
| 지하1·2층 | 1399×1058 | 0.686 |
| 지하3층 | 1402×1057 | 0.685 |

- 원본 사이트의 좌표(`도면표시호실.위치` 의 `top`/`left`)는 **"도면을 폭 960px로 줄여서 표시한 화면" 기준**입니다.
- **가로**는 이미 `(left-180)/960` 비율로 계산해서 폭이 달라도 맞습니다.
- **세로**는 `top`(px)을 이미지의 `naturalHeight` 로 나눕니다(`FloorGuide.svelte` 의 `p.y / planHeight`). 폭이 960이 아니면 `top` 의 기준 높이가 `naturalHeight` 가 아니라 **`naturalHeight × 960 / naturalWidth`** 라서, 라벨이 위로 쏠립니다(1층은 약 0.69배로 눌림).
- 폭이 960 인 도면(다른 모든 건물)은 두 값이 같아서 **지금도 맞습니다.**

## 2. 수정
- 도면 이미지 `onload` 에서 `naturalHeight` 대신(또는 함께) **960폭으로 줄였을 때의 높이**를 저장합니다.
```ts
// FloorGuide.svelte — onload
const img = e.currentTarget as HTMLImageElement;
planHeight = img.naturalHeight * (PLAN_WIDTH_PX / img.naturalWidth);   // 960폭 기준 높이. 폭이 960이면 naturalHeight 와 같다
```
- `planHeight` 를 쓰는 곳은 그대로 두면 됩니다. 이름은 그대로 `planHeight` 로 쓰되 값의 뜻만 "960폭 기준 높이"로 바뀝니다.
  - 라벨 초기 위치: `top: ${p.y / planHeight * 100}%`
  - `relayout()` 의 `y: (pin.y / planHeight) * height`
  - `{#if planHeight}` 로 핀 렌더를 막는 조건
- `PLAN_WIDTH_PX`(960)는 `floors.ts` 에서 이미 내보내고 있습니다. `floors.ts` 의 `RoomPin.y` 주석("도면 원본 px (이미지 높이를 알아야 비율로 바꿀 수 있어 px 로 둔다)")에 "960폭으로 줄인 화면 기준 px" 라고 덧붙여 두세요.
- 층을 바꿀 때 `planHeight` 가 이전 층 값으로 남지 않게, 이미지가 바뀌면(`floor.image` 변경) `onload` 가 다시 불리는지 확인하세요(이미 같은 방식이면 변경 필요 없음).

## 3. 검증한 내용
- 미래혁신관 1층에 현재 공식으로 라벨 좌표를 찍으면 118호가 건물 밖에, 101호가 벽 위에 찍힙니다. 위 공식(모든 좌표에 `도면폭/960` 배율)으로 찍으면 **101~119호가 전부 해당 호실 안에** 들어갑니다.
- 제1공학관·중앙도서관 1층(폭 960)은 현재 공식으로도 호실 안에 정확히 들어가므로 이번 수정의 영향이 없습니다.

## 4. 확인 방법
1. **미래혁신관 1층**: 101~119호 라벨이 각각 해당 호실 근처에 있다(118호는 왼쪽 아래의 작은 방, 119호는 왼쪽의 큰 방, 건물 밖에 뜬 라벨이 없다).
2. **미래혁신관 2·3·4층과 지하1층**도 한두 개씩 눈으로 확인한다(폭이 1412, 1227, 1278, 1399로 모두 다르다).
3. **제1공학관 1층 등 다른 건물**은 수정 전과 위치가 같다.
4. 층 탭을 옮겨 다녀도(미래혁신관 ↔ 다른 건물, 층 ↔ 층) 라벨이 이전 층의 높이로 계산되지 않는다.
5. 모바일 폭에서도 같다(비율 계산이라 화면 폭과 무관해야 한다).

## 5. 백엔드
- 변경 없음.

## 끝나면
위 **여섯 가지**(캠퍼스맵 건물 선택 해제, 활동 하나뿐인 공지의 하단 버튼, 세부 일정 선택 담기, 홈 '저장한 공지만' 위치, 세부 일정 제목 표시, 층별 안내 미래혁신관 세로 위치)를 모두 반영했다면 **이 파일(`frontend/BACKEND_CHANGES.md`)을 삭제**하고 커밋하세요.
