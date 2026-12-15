# 백엔드 변경에 따른 프론트 수정 목록

> **이 파일은 임시 전달 문서입니다. 아래 수정을 모두 끝냈다면 이 파일(`frontend/BACKEND_CHANGES.md`)을 삭제하세요.**
> 백엔드 `dev-backend` 의 변경이 `main` 에 합쳐져 배포되면 응답이 아래처럼 바뀝니다. 프론트를 먼저(또는 같이) 맞춰 두세요.
> 상세 규격은 `backend/docs/03_API명세.md`, 동작 설명은 `backend/docs/01_기능정의서.md` 참고.

## 1. 활동은 "일정 하나" — 신청 칸(`apply_*`) 삭제 (필수·깨짐)
공지 하나의 `activities` 가 **신청 기간 / 합격자 발표 / 행사 일시 / 납부 기간을 각각 별도의 활동**으로 내려옵니다. 한 활동 안에 신청과 일시를 같이 담지 않습니다.

- `GET /posts/{id}` 의 `activities[]` 에서 **삭제**: `apply_start`, `apply_end`, `apply_start_time`, `apply_end_time`
- 남는 필드: `id, title, start_date, end_date, start_time, end_time, location, alert_kind, sessions, saved, saved_event_id`
  - `start_date~end_date`: 그 일정의 날짜 또는 기간(하루면 `end_date` null). `start_time`/`end_time`: 시작일/종료일의 시각.
  - 신청 기간은 제목에 `신청`·`접수`·`제출` 이 붙은 활동(예: `재입학 신청`, 2027-01-04 09:00 ~ 01-08 17:00).
- **마감일만 있는 활동**은 `start_date` 가 **null** 이고 `end_date`·`end_time` 이 마감입니다(예: `정규 퇴사`, end_date 12/22, end_time 17:00). 목록에서는 "마감 12/22 17:00" 처럼 보여 주세요.
  이 활동을 일정에 담으면 **서버가** 마감일·마감 시각을 일정의 `start_date`·`start_time` 으로 바꿔 저장합니다(일정 응답은 항상 `start_date` 가 있음).
- 고칠 곳
  - `src/lib/api/mappers.ts` — `RawActivity`(apply_* 제거), `toActivity`(applyStart… 제거)
  - `src/lib/types.ts` — `NoticeActivity` 에서 `applyStart/applyEnd/applyStartTime/applyEndTime` 제거
  - `src/routes/notices/[id]/+page.svelte` — 활동 목록의 "신청" 줄(`a.applyStart || a.applyEnd`) 제거, `dated` 판정에서 apply 제거, `start_date` 가 없고 `end_date` 만 있는 경우(마감) 표시 추가
  - i18n `notice.activityApply` 등 안 쓰게 된 키 정리

## 2. 담은 일정의 `phase` 삭제, 한 줄 삭제 기능 제거 (필수·깨짐)
- `EventOut`(`/schedule/month`, `/schedule/upcoming`, `/home` 의 일정, `POST /me/events` 응답)에서 **`phase` 필드 삭제**. 신청 줄/활동 줄로 나뉘던 같은 `id` 의 두 줄은 이제 없습니다.
  - 같은 `id` 가 여러 줄로 나오는 경우는 **세부 일정(`sessions`)이 있을 때만**(세부 일정마다 한 줄). 이건 그대로입니다.
- `DELETE /me/events/{id}` 는 이제 **일정 전체만** 삭제합니다. `?phase=` 쿼리는 지원이 끝났습니다(무시됨).
- `start_time`/`end_time` 의미: 항상 시작일의 시각 / 종료일의 시각(신청 줄 특례 없음).
- 고칠 곳
  - `src/lib/types.ts` — `EventPhase`, `CalendarEvent.phase`, id 만들 때 쓰는 `e.phase ?? ''`
  - `src/lib/api/mappers.ts` — `phase` 매핑(라인 ~120, ~235)
  - `src/lib/api/types.ts`, `real.ts` — `removeEvent(id, phase?)` → `removeEvent(id)`
  - `src/lib/stores/schedule.svelte.ts` — `removeEvent(..., onlyPhase)`(라인 ~127), 같은 활동 세부 일정 줄 판정의 `e.phase === event.phase`(라인 ~156)
  - `src/lib/components/DeleteEventDialog.svelte` — "신청 줄만/활동 줄만 삭제" 선택 UI 제거(일정 전체 삭제 확인만)
  - `src/lib/components/UpcomingList.svelte`, `src/routes/schedule/+page.svelte` — `e.phase === 'apply'` 로 라벨/D-day 문구를 바꾸던 부분 제거(제목이 이미 `… 신청`). i18n `schedule.applyPhase`, `schedule.applyDue` 정리

## 3. 공지 대상(`target`)에 학적 추가, 학년 5(초과학기) (권장)
- `GET /posts/{id}` 의 `target` 에 **`statuses`**(`enrolled|leave|graduated`, 빈 배열=제한 없음)가 추가됐고, `grades` 에 **5(초과학기)** 가 올 수 있습니다. 졸업예정자 공지는 보통 `grades:[4,5]`, `statuses:['enrolled']`.
- 공지 상세의 대상 표시에 학적 칩(`my.status.enrolled|leave|graduated` 번역 재사용)을 추가하고, 학년 5 는 `my.extraSemester`(초과학기)로 표시하세요(`{g}학년` 으로 나오면 "5학년" 이 됨).
- 고칠 곳: `src/lib/api/mappers.ts`(target 매핑 ~180행), `src/lib/types.ts`(`grades` 근처 `statuses` 추가), `src/routes/notices/[id]/+page.svelte`(~59행 대상 표시)
- 프로필 `grade` 는 1~5 만 허용(6 은 422). 설정 화면은 이미 1~5 라 그대로 두면 됩니다.

## 4. 학식: 식단 없음 / 운영 안내 (권장)
`GET /cafeteria`, `/cafeteria/week`, `/home` 의 `today_meals` 의 식당 항목(`cafeterias[]`)에 필드 2개가 추가됐습니다.
- `message`: 그날 올라온 식단이 없을 때(`meals` 가 빈 배열) 보여 줄 안내 문구(예: "등록된 식단이 없습니다", "방학 중에는 학생식당을 운영하지 않아요"). 식단이 있으면 `null`.
- `notice`: 식단은 있지만 운영 시간 변경 등 안내가 있을 때(예: "방학 중에는 한식뷔페·셀프라면만 11:00~13:30에 운영해요"). 없으면 `null`. 식당 이름 아래에 작게 표시.
- 운영 시간이 바뀐 날은 `meals[].start_time/end_time` 이 이미 바뀐 값으로 내려옵니다.
- 고칠 곳: `src/lib/api/mappers.ts`(식당 매핑), `src/routes/meal/+page.svelte`(+ 홈의 오늘 학식 카드). 빈 칸 대신 `message` 를 보여 주세요.

## 5. 캠퍼스맵 건물 소식 (확인)
- `GET /buildings` 각 건물의 `alerts` 와 `GET /campus/alerts` 의 항목에서 **`post_id` 가 `null` 일 수 있습니다**(공지 없이 수동으로 등록한 공사 소식). `src/lib/api/mappers.ts` 의 `toAlert`(~251행) 가 `String(a.post_id)` 로 바꾸고 있어 `"null"` 문자열이 되니, null 이면 공지 링크를 만들지 않도록 처리하세요.
- 소식 종류는 `power|water|network|construction|event`. 이제 **`event`** 는 특정 건물에서 열리는 특강·세미나·전시·공연·축제입니다. 건물은 공지가 아니라 **활동의 장소**로 연결되어, 건물을 눌렀을 때 그 건물의 행사만 나옵니다.
- `alerts[]` 항목: `kind, post_id(null 가능), title, activity_title, start_date, end_date(null=종료일 미정, 진행 중), start_time, end_time, location, active`. `end_date` 가 null 인 소식도 있습니다.

## 6. 알림(푸시) (확인)
- 서비스워커는 payload 의 `url` 로 이동하는 기존 방식 그대로입니다. 이동 주소가 **`/notices/{id}`**(공지 1건), **`/notices`**(새 공지 묶음), **`/schedule`**(내 일정 D-day), **`/map`**(팔로우 건물 소식 묶음·수동 소식) 로 바뀌었으니 라우트가 열리는지 확인하세요.
- 알림마다 `tag` 가 달라 알림이 서로 대체되지 않고 쌓입니다(`renotify` 불필요).
- **팔로우 안내 문구**: 건물을 팔로우하면 ① 그 건물과 관련된 새 공지(중요도 무관), ② 그 건물의 **정전·단수·인터넷 장애·공사** 소식이 시작될 때(진행 중이거나 7일 이내) 알림이 갑니다. 캠퍼스맵 팔로우 버튼 주변 설명이 있다면 이에 맞게 고쳐 주세요.
- 담은 일정이 팔로우한 건물의 정전·단수·인터넷·공사 소식이면 D-day 알림은 오지 않습니다(이미 건물 소식으로 알렸기 때문).

## 7. 그 밖에 바뀐 점 (참고)
- 담은 일정의 D-n 알림은 일정의 시작일에, 기간 일정(`end_date` 있음)은 끝나는 날에도 한 번 더 갑니다. 제목 `[D-3] 일정명`, 당일 `[D-Day]`.
- 공지에서 활동이 늘어났습니다(신청·발표·행사가 각각 활동). 공지 상세의 활동 목록이 길어질 수 있어 한 공지의 활동 수(최대 15개) 표시를 확인하세요.
- 공지의 건물 연결(`buildings`)은 그대로이며, 본문에 이름이 나온 건물이 연결됩니다.

## 확인 순서 제안
1. 위 1·2번(깨지는 변경)부터 고치고, 백엔드 배포 후 공지 상세·일정 탭·삭제가 정상인지 확인
2. 3·4·5번 표시 추가
3. 모두 끝나면 **이 파일을 삭제**하고 커밋
