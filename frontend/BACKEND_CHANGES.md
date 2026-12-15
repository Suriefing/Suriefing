# 프론트 수정 사항: 홈 '세부필터' 아이콘으로 필터 버튼 접기/펼치기

> **이 파일은 임시 전달 문서입니다. 아래 수정을 모두 끝냈다면 이 파일을 삭제하세요.**
> 대상 파일: `frontend/src/routes/+page.svelte`(홈), `frontend/src/lib/stores/home.svelte.ts`, `frontend/src/lib/components/Icon.svelte`, `frontend/src/lib/i18n/ko.ts`·`en.ts`

## 1. 무엇을 바꾸나
홈 공지 영역의 검색창 **맨 오른쪽에 '세부필터' 아이콘 버튼**을 두고, 이 버튼을 누를 때마다 아래 필터 버튼들을 **보였다 숨겼다(토글)** 합니다.

- 아이콘을 누르면 표시되는 것: **'저장한 공지만' 버튼**과 **'대상' 필터 버튼들**(교직원·대학원생·재학생, 재학생을 켰을 때 나오는 학년 버튼 포함)
- 기본은 **접힘**(숨김)입니다.
- 지금은 위 버튼들이 항상 펼쳐져 있어서 화면을 많이 차지합니다.

### 항상 보이는 것 / 토글로 숨기는 것
| 항목 | 현재 | 변경 후 |
|---|---|---|
| 맞춤만 | 항상 표시 | **그대로 항상 표시** |
| 중요·긴급만 | 항상 표시 | **그대로 항상 표시** |
| 읽지 않은 공지만 | 항상 표시 | **그대로 항상 표시** |
| **저장한 공지만** | 항상 표시 | **아이콘을 눌렀을 때만 표시** |
| **대상**(교직원·대학원생·재학생) + 학년 | 항상 표시 | **아이콘을 눌렀을 때만 표시** |

## 2. 화면 구성

```
변경 전
[ 🔍 검색어 입력                          ✕ ]
[전체][통합공지][대출·장학] ...                     ← 채널 칩
+ 맞춤만  + 중요·긴급만  + 읽지 않은 공지만  + 저장한 공지만
대상  + 교직원  + 대학원생  + 재학생
      + 1학년 + 2학년 + 3학년 + 4학년 + 초과학기     ← 재학생을 켰을 때

변경 후 (접힘)
[ 🔍 검색어 입력                      ✕ ] [⚙]     ← 맨 오른쪽에 세부필터 아이콘
[전체][통합공지][대출·장학] ...
+ 맞춤만  + 중요·긴급만  + 읽지 않은 공지만

변경 후 (펼침: ⚙ 를 눌렀을 때)
[ 🔍 검색어 입력                      ✕ ] [⚙]
[전체][통합공지][대출·장학] ...
+ 맞춤만  + 중요·긴급만  + 읽지 않은 공지만  + 저장한 공지만
대상  + 교직원  + 대학원생  + 재학생
      + 1학년 + 2학년 + 3학년 + 4학년 + 초과학기     ← 재학생을 켰을 때
```

- 검색 입력은 `flex-1` 로 늘리고, 아이콘 버튼은 입력 **바깥 오른쪽**에 둡니다(입력 안쪽 오른쪽에는 이미 검색어 지우기 `✕` 버튼이 있어서 겹치지 않게).
- 아이콘 버튼 크기는 검색창과 같은 높이(`h-11`, 정사각형)로 맞춥니다. 모바일(360px)에서도 입력 + 버튼이 한 줄에 들어가야 합니다.
- 켜져 있으면(펼침) 버튼 배경을 `bg-accent-soft text-accent-ink` 로 강조해 상태를 보여 줍니다. 꺼져 있으면 `text-fg-2 border border-line`.

## 3. 상태와 동작
- **펼침 여부 저장**: `homeState`(`home.svelte.ts`)에 `filterOpen = $state(false)` 를 추가합니다. 공지를 열었다가 뒤로 돌아와도 펼침 여부가 유지됩니다(검색어·필터와 같은 방식).
- **숨겨진 필터가 켜져 있을 때 알려 주기(중요)**: 접힌 상태에서도 '저장한 공지만'이나 대상 필터가 켜져 있으면 목록에는 그대로 적용됩니다. 사용자가 모르고 지나치지 않게 **아이콘에 작은 점 또는 켜진 개수 배지**를 붙이세요.
  - 켜진 개수 = (`hs.bookmarked` 면 1) + `hs.audience.length` (학년 `hs.grades` 는 재학생이 켜져 있을 때만 의미가 있으므로 세지 않아도 됨)
  - 개수가 0이면 배지를 숨깁니다.
- **처음 열릴 때**: 숨겨진 필터가 이미 켜져 있는 상태(예: 이전 방문의 필터가 복원됨)이면 기본을 **펼침**으로 시작해도 좋습니다. 접힌 채로 필터가 걸려 있는 것을 피하려는 선택입니다(배지만으로 충분하다고 보면 접힘 유지).
- **필터 초기화**: `hs.clearFilters()`(필터 모두 끄기)는 펼침 여부를 바꾸지 않습니다.
- **로그인하지 않은 경우**: '저장한 공지만'은 기존처럼 눌렀을 때 로그인 안내 토스트가 나옵니다(변경 없음). 세부필터 아이콘 자체는 로그인과 무관하게 항상 동작합니다.
- 대상 필터는 비로그인도 쓸 수 있으므로 펼치면 그대로 보입니다.

## 4. 구현 가이드

### 4-1. 아이콘 (`Icon.svelte`)
현재 필터 모양 아이콘이 없으니 `Icon.svelte` 에 추가해서 쓰세요(이름 예: `filter`).

### 4-2. 상태 (`home.svelte.ts`)
```ts
/** 세부 필터 영역(저장한 공지만·대상)을 펼쳤는지 */
filterOpen = $state(false);
```

### 4-3. 홈 (`+page.svelte`)
- 검색창 블록(`role="search"`, `relative mt-3` 안의 `<input>`)을 `flex gap-2` 행으로 바꾸고, 기존 `relative` 입력 래퍼에 `min-w-0 flex-1` 을 줍니다. 오른쪽에 버튼을 추가합니다.
```svelte
<div class="mt-3 flex gap-2" role="search">
  <div class="relative min-w-0 flex-1"> <!-- 기존 검색 아이콘 + input + ✕ 그대로 -->
  </div>
  <button
    type="button"
    onclick={() => (hs.filterOpen = !hs.filterOpen)}
    aria-expanded={hs.filterOpen}
    aria-controls="home-extra-filters"
    aria-label={t('home.filterToggle')}   <!-- 문구 키는 새로 만들어 쓰세요(예: '세부 필터 열기·닫기') -->
    class="relative flex size-11 shrink-0 items-center justify-center rounded-xl border transition-colors
      {hs.filterOpen ? 'border-transparent bg-accent-soft text-accent-ink' : 'border-line bg-surface text-fg-2 hover:border-line-strong'}"
  >
    <Icon name="filter" size={18} />
    {#if hiddenFilterCount > 0}
      <span class="absolute -top-1 -right-1 flex min-w-4 items-center justify-center rounded-full bg-accent px-1 text-[10px] font-bold text-white">{hiddenFilterCount}</span>
    {/if}
  </button>
</div>
```
- `hiddenFilterCount` 는 `$derived` 로: `(hs.bookmarked && session.authed ? 1 : 0) + hs.audience.length`
- 세부 필터 줄에서 **'저장한 공지만' 토글만** `{#if hs.filterOpen}` 으로 감쌉니다(맞춤만·중요·읽지 않은 공지만은 그대로).
- '대상' 줄과 학년 줄 전체(`role="group" aria-label={t('home.audience')}` 와 `{#if hs.audience.includes('undergrad')}` 블록)를 `<div id="home-extra-filters">` 로 묶어 `{#if hs.filterOpen}` 안에 둡니다.
  - 주의: '저장한 공지만' 버튼이 다른 세부 필터와 같은 줄(`flex flex-wrap`)에 있으므로, 펼침 때 줄바꿈이 어색하면 '저장한 공지만'을 대상 줄 앞에 두어도 됩니다.
- 접힘/펼침 시 목록 높이가 바뀌어도 스크롤 위치가 튀지 않게, 필요하면 간단한 높이 전환(`transition:slide`)을 쓰세요(`prefers-reduced-motion` 이면 끄기).

## 4. 설정 페이지: 프로필 안내 문구가 모바일에서 `...` 으로 잘림
- **증상**: 설정(마이) 페이지 프로필 카드에서 프로필을 아직 설정하지 않았을 때 나오는 안내 `프로필을 설정하면 나에게 맞는 공지를 먼저 보여드려요` 가 모바일에서 중간에 `...` 으로 잘려 뒷부분이 보이지 않는다.
- **원인**: `src/routes/my/+page.svelte` 의 프로필 카드(259행 부근) `<p class="mt-0.5 truncate text-[13.5px] text-white/65">{profileLine}</p>` 에 `truncate`(한 줄 고정 + 말줄임)가 걸려 있다. 프로필이 있을 때의 짧은 줄(전공 · 학년 · 학적)에는 맞지만, 프로필이 없을 때의 긴 안내 문구(`my.profileEmpty`)도 같은 한 줄에 넣어서 잘린다.
- **수정**: 안내 문구는 잘리지 않고 **줄바꿈으로 전부 보이게** 한다. 예: 프로필이 없을 때(`!session.user?.profile`)만 `truncate` 를 빼고 `break-keep`(한글 단어 단위 줄바꿈) + `leading-snug` 를 쓰거나, `truncate` 를 `line-clamp-2` 이상으로 바꾼다. 프로필이 있을 때의 한 줄 요약은 지금처럼 `truncate` 를 유지해도 된다.
- 영어 문구(`Set up your profile to see the notices that matter to you first`)가 더 길어서 같은 문제가 있으니 함께 확인한다(360px 폭에서 두 언어 모두 끝까지 보이는지).

## 5. 백엔드
- 변경 없음. 이미 `GET /posts?bookmarked=true`, `affiliation`, `grade` 쿼리를 지원합니다(프론트 `real.ts` 에 반영되어 있음).

## 끝나면
위를 모두 반영했다면 **이 파일(`frontend/BACKEND_CHANGES.md`)을 삭제**하고 커밋하세요.
