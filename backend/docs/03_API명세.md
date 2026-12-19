# API 명세

서버 실행 후 **`/docs`(Swagger UI)**, **`/openapi.json`** 에서 요청/응답 스키마 전체를 볼 수 있다(프론트 타입 생성용). 이 문서는 엔드포인트 개요다.

- 인증: `Authorization: Bearer <JWT>` (Kakao 로그인 후 발급). 🔓 = 토큰이 있으면 개인화, 없어도 동작.
- 내부(크롤러): `X-API-Key: <INTERNAL_API_KEY>`. 일반 사용자/프론트는 사용하지 않는다.
- 시각은 UTC(`Z`), 날짜는 `YYYY-MM-DD`(KST 기준). `d_day`는 오늘=0, 지난 날짜는 음수.
- 오류: `{"detail": "메시지"}` + HTTP 상태코드(401 로그인 필요, 404, 422 검증 실패).

| 분류 | 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|---|
| health | `GET` | `/health` | 공개 | health |
| auth | `GET` | `/auth/kakao/login` | 공개 | 카카오 로그인 시작(브라우저 이동용) |
| auth | `GET` | `/auth/kakao/callback` | 공개 | 카카오 콜백(카카오 콘솔 Redirect URI로 등록) |
| auth | `POST` | `/auth/kakao/withdraw` | 🔒 로그인 | 회원 탈퇴 시작(카카오 재로그인으로 본인 확인 → 연결 끊기 → 삭제) |
| auth | `POST` | `/auth/dev-login` | 공개 | 개발용 로그인(DEV_LOGIN_ENABLED=true 일 때만) |
| home | `GET` | `/home` | 🔓 선택(로그인 시 개인화) | 홈 브리핑(새 공지·이번 주 마감·다가오는 일정·오늘 학식) |
| posts | `GET` | `/posts` | 🔓 선택(로그인 시 개인화) | 공지 목록(홈) |
| posts | `GET` | `/posts/{post_id}` | 🔓 선택(로그인 시 개인화) | 공지 상세(AI 요약 + 본문) |
| posts | `PUT` | `/posts/{post_id}/read` | 🔒 로그인 | 공지 읽음 처리(상세를 열 때 호출, 여러 번 불러도 안전) |
| posts | `PUT` | `/posts/{post_id}/bookmark` | 🔒 로그인 | 공지 별표 저장(여러 번 불러도 안전) |
| posts | `DELETE` | `/posts/{post_id}/bookmark` | 🔒 로그인 | 공지 별표 해제(저장하지 않은 공지여도 204) |
| channels | `GET` | `/channels` | 공개 | 공지 채널 목록(홈 필터 칩 순서) |
| schedule | `GET` | `/schedule/month` | 🔓 선택(로그인 시 개인화) | 월간 달력(내가 담은 일정 + 학사일정) |
| schedule | `GET` | `/schedule/upcoming` | 🔓 선택(로그인 시 개인화) | 다가오는 일정 |
| my-events | `POST` | `/me/events` | 🔒 로그인 | 일정 담기(공지의 "+ 일정" 버튼은 대표 활동을 담는다 / 활동 버튼 / 직접 추가) |
| my-events | `DELETE` | `/me/events/{event_id}` | 🔒 로그인 | 담은 일정 삭제 |
| cafeteria | `GET` | `/cafeteria` | 공개 | 하루 식단(식당별) |
| cafeteria | `GET` | `/cafeteria/week` | 공개 | 주간 식단(월~일, 학식 화면의 날짜 탭용) |
| buildings | `GET` | `/buildings` | 🔓 선택(로그인 시 개인화) | 캠퍼스맵 건물 목록(공지 수·팔로우 여부·건물 소식 `alerts` 포함) |
| campus | `GET` | `/campus/alerts` | 🔓 공개 | 캠퍼스 소식 — 본교 전체 소식과 모든 건물의 소식을 합친 것(오늘 진행 중이거나 앞으로 시작하는 것) |
| buildings | `PUT` | `/buildings/{building_id}/follow` | 🔒 로그인 | 건물 팔로우(관련 공지 우선 알림) |
| buildings | `DELETE` | `/buildings/{building_id}/follow` | 🔒 로그인 | 건물 팔로우 해제 |
| users | `GET` | `/users/me` | 🔒 로그인 | 내 정보(프로필·설정·팔로우 건물) |
| users | `PUT` | `/users/me/profile` | 🔒 로그인 | 내 정보 저장(마이 > 저장) |
| users | `PATCH` | `/users/me/settings` | 🔒 로그인 | 앱 설정(알림/테마/언어) 부분 수정 |
| users | `DELETE` | `/users/me` | 🔒 로그인 | 회원 탈퇴 — 개발용 계정만(카카오 계정은 403, `POST /auth/kakao/withdraw` 사용) |
| push | `GET` | `/push/vapid-key` | 공개 | 프론트가 pushManager.subscribe에 쓸 공개키 |
| push | `POST` | `/push/subscriptions` | 🔒 로그인 | 이 기기의 푸시 구독 등록(같은 endpoint면 갱신) |
| push | `DELETE` | `/push/subscriptions` | 🔒 로그인 | 이 기기의 푸시 구독 해제 |
| internal | `POST` | `/internal/posts/filter-new` | 🔑 내부 키 | 아직 DB에 없는 공지만 골라내기 |
| internal | `POST` | `/internal/posts/dedupe` | 🔑 내부 키 | 이미 저장된 중복 공지 정리(`apply=false` 는 대상만 보여 줌, `apply=true` 로 실행) |
| internal | `POST` | `/internal/posts` | 🔑 내부 키 | 공지 저장(푸시는 크롤링 후 `/internal/notify/new-posts` 로 일괄) |
| internal | `PUT` | `/internal/meals` | 🔑 내부 키 | 식단 입력(식당·날짜·식사·코너 기준 upsert) |
| internal | `PUT` | `/internal/academic-events` | 🔑 내부 키 | 학사일정 입력((제목, 시작일) 기준 upsert) |
| internal | `POST` | `/internal/crawl-runs` | 🔑 내부 키 | 크롤러 소스별 실행 결과 기록 |
| internal | `POST` | `/internal/notify/new-posts` | 🔑 내부 키 | 새 공지 + 팔로우한 건물 소식(정전·단수·인터넷 장애·공사) 푸시 알림 실행(크롤링이 끝난 뒤 1회. 여러 건이면 한 통으로 묶음) |
| internal | `POST` | `/internal/reminders/run` | 🔑 내부 키 | 담은 일정 D-n 푸시 알림 실행(매일 1회 호출) |

## 주요 요청/응답 메모

### GET /posts
쿼리: `channel`(채널 key), `sort`(`importance`\|`latest`\|`deadline`), `q`, `building_id`, `unread`(true 면 읽지 않은 공지만 — 최근 `UNREAD_DAYS`(7)일 안에 올라온 글 중 안 연 것, 로그인 필요), `important`(true 면 긴급·필수만), `for_me`(true 면 `matches_me` 인 공지만 — 대상이 '전체'인 공지는 빠진다. 단 건물/시설물 공지(카테고리 시설·안전 또는 활동에 정전·단수·인터넷·공사 소식)는 대상이 전체여도 함께 나온다, 로그인 필요), `bookmarked`(true 면 별표로 저장한 공지만, 로그인 필요), `affiliation`(`staff`교직원\|`grad`대학원생\|`undergrad`재학생, **여러 개 가능**: `?affiliation=staff&affiliation=grad` — **대상자 필터**, 고른 대상 중 하나라도 해당하는 공지만이고 대상 제한이 없는 공지는 항상 포함), `grade`(1~4, 5=초과학기, 여러 개 가능: 재학생의 학년들. 없으면 모든 학년, `grade` 만 주면 재학생을 고른 것으로 봄. 범위 밖이면 422), `page`(1~), `size`(1~100)
```json
{"items":[{"id":12,"channel":{"key":"dorm","name":"기숙사"},"title":"동계방학 기숙사 잔류 신청 안내",
  "summary":"방학 중 거주 희망자는 기간 내 신청","category":"기숙사","importance":"required",
  "posted_at":"2026-11-25T15:00:00Z","deadline":"2026-11-30","d_day":3,"url":"https://…","is_new":true,
  "is_pinned":false,"has_attachment":false,"buildings":[{"id":14,"name":"기숙사"}],"matches_me":true,"saved":false,"saved_event_id":null,"is_read":false}],
 "total":120,"page":1,"size":20}
```
`matches_me` 는 대상 조건이 정해져 있고 내 프로필이 그에 맞을 때만 true(대상이 '전체'인 공지는 false). 로그인하지 않으면 `matches_me`·`saved`·`saved_event_id`·`is_read`·`bookmarked` 는 null. `saved_event_id` 는 일정에 담았을 때 그 일정 id(`DELETE /me/events/{id}` 에 사용), `is_read` 는 상세를 열어 `PUT /posts/{id}/read` 로 기록한 공지, `bookmarked` 는 별표로 저장한 공지(`PUT|DELETE /posts/{id}/bookmark`). 저장한 공지만 보려면 `GET /posts?bookmarked=true`(로그인 필요, 채널·검색·정렬과 함께 쓸 수 있다).

**대상자 필터(`affiliation`·`grade`) 판정**: 고른 대상마다 아래 규칙으로 판정하고 하나라도 맞으면 통과한다(합집합). 재학생에 `grade` 를 여러 개 주면 그 학년들 중 하나만 맞아도 된다. 공지의 `target` 에서 비어 있는 항목은 제한 없음(모두에게 해당)이다. ① `affiliations` 가 있으면 선택한 대상이 그 안에 있어야 한다. ② 소속은 비었지만 `grades`·`statuses` 가 있으면(학년·학적을 제한한 공지) 재학생 대상으로 본다. ③ 재학생을 고르면 `statuses` 에 `enrolled` 가 없는 공지(휴학생·졸업생 전용)는 제외하고, `grade` 를 주면 `grades` 에 그 학년이 있어야 한다(`grades` 가 비면 통과). 기숙사·유학생·셔틀 전용 같은 부가 조건은 보지 않는다. 조건에 맞는 **전체 공지**를 읽어 거르며(본문은 읽지 않음) `total` 도 그 결과 건수다. `for_me`·`bookmarked`·채널·검색·정렬과 함께 쓸 수 있다.

`importance`: `urgent`(긴급) `required`(필수) `recommended`(권장) `normal`(일반). 홈의 `중요` 배지는 urgent/required에 붙이는 것을 권장.

### GET /home
```json
{"date":"2026-11-27","nickname":"수원이","new_count":2,"unread_count":7,"deadline_week_count":5,
 "top_deadline":{"post_id":79,"title":"…","d_day":2},
 "upcoming_events":[{"id":3,"kind":"academic","title":"학기말고사","start_date":"2026-12-08","end_date":"2026-12-14","d_day":11}],
 "today_meals":[{"key":"student","name":"학생식당","location":"종합강의동","meals":[{"meal_type":"lunch","label":"중식","corner":"Little Kitchen","menu":["장칼국수","…"],"start_time":"11:00","end_time":"14:00","price":6500}]}]}
```

### GET /posts/{id} — 활동별 일정
응답에 `activities` 배열이 추가된다(없으면 `[]`). 각 항목: `id`, `title`(캘린더용 짧은 일정명), `start_date`·`end_date`(일정의 날짜 또는 기간. 마감일만 있으면 `start_date`는 null이고 `end_date`·`end_time`이 마감. 이 활동을 일정에 담으면 마감일·마감 시각이 일정의 `start_date`·`start_time`이 된다), `start_time`·`end_time`('HH:MM', 시작일·종료일의 시각. 날짜 하나에 '17:00까지'만 있으면 그 시각이 `end_time`), `location`(공지에 적힌 장소 문구, 예: '미래혁신관 114호'), `buildings`(`[{id,name}]` 이 활동의 **관련 건물**: AI 가 활동마다 뽑은 건물 이름. `location` 과 다른 필드이며 공지의 `buildings` 와도 따로 판단한다. 세부 일정이 있으면 빈 배열이고 건물은 세부 일정마다), `alert_kind`, `is_primary`(대표 활동: 한 가지 일을 단계로 나눈 공지의 신청 활동, 공지당 최대 하나. 끝나는 날이 공지의 `deadline`), `sessions`(세부 일정 `[{id, start_date, end_date, start_time, end_time, location, campus_wide, buildings}]` — `id` 는 일부만 담을 때 쓴다), `saved`·`saved_event_id`(로그인 시). 공지 하나에 활동이 여러 개면 각각 '일정에 추가' 버튼을 둔다. `activities` 는 **시작일 순**(마감일만 있는 활동은 마감일 기준, 같은 날이면 시각 → 공지에 적힌 순서)으로 내려간다. 공지 응답(목록·상세)의 `schedule_activity_id`는 공지의 '일정 추가' 버튼이 담는 활동 id다: 대표 활동(`is_primary`), 없으면 날짜가 있는 활동이 하나뿐일 때 그 활동, 그 외(활동이 없거나 여럿)는 null. 공지 자체의 `saved`·`saved_event_id`는 공지 단위로 담은 일정 또는 이 활동을 담은 일정이 있을 때만 채워진다(다른 활동만 담았으면 false).

- **활동 하나는 일정 하나**(날짜 또는 기간 하나)다. 신청 기간, 합격자 발표, 행사 일시, 납부 기간처럼 날짜가 다른 일은 각각 별도의 활동이고, 각각 '일정에 추가'할 수 있다(제목에 '신청'·'접수'·'제출'이 붙은 활동이 신청 기간이다). 같은 일의 여러 회차만 `sessions` 로 묶는다. 이전 버전의 `apply_start`·`apply_end`·`apply_*_time` 필드는 삭제됐다.
- **`sessions`(세부 일정)**: 같은 활동이 날짜·시간·건물을 달리해 여러 번 있을 때(일차별 정전, 건물별 단수) 활동은 하나로 두고 회차를 여기에 담는다. 항목: `id`, `start_date`, `end_date?`, `start_time?`, `end_time?`, `location?`(공지에 적힌 건물 원문), `campus_wide`(본교 전체), **`label?`**(줄의 제목: 차수 `1차`·`2회차`나 줄마다 다른 이름 `솔로·앙상블 콘서트`. 건물·날짜만으로 구분되는 줄 — 건물별 석면조사·단수·정전 — 은 `null`), `buildings`(`[{id,name}]`, 건물 목록과 연결된 건물). 세부 일정이 있으면 활동의 `start_date`·`end_date` 는 세부 일정의 가장 이른/늦은 날이고 `start_time`·`end_time` 은 null. 없으면 `[]`.
- **`alert_kind`**: 시설·행사 소식이면 `power`(정전)·`water`(단수)·`network`(인터넷)·`construction`(공사)·`event`(특강·전시·공연·축제 같은 행사)·`open`(개방: 시험기간 열람실 24시간 개방, 기숙사 통금 해제 같은 한시적 개방), 아니면 null. 캠퍼스맵 '건물 소식'(`GET /buildings` 의 `alerts`, `GET /campus/alerts`)의 원천이다.

`unread_count` 는 읽지 않은 **맞춤** 공지 수로, `GET /posts?unread=true&for_me=true` 의 total 과 같다(비로그인 null. 대상이 '전체'인 공지는 세지 않는다(건물/시설물 공지는 예외로 센다). 프로필이 비어 있으면 대상을 모름으로 보아, 대상이 정해진 공지는 맞는 것으로 센다).

### 회원 탈퇴 (카카오 재인증)
1. `POST /auth/kakao/withdraw` (Bearer) → `{"redirect_url": "https://kauth.kakao.com/...&prompt=login"}` — 프론트가 이 주소로 **페이지 이동**
2. 사용자가 카카오에 다시 로그인 → `/auth/kakao/callback` 이 탈퇴 요청임을 확인(state 의 intent)하고 같은 카카오 계정인지 검사
3. 같으면 카카오 연결 끊기(`/v1/user/unlink`, 사용자 토큰) → 계정·개인 데이터 삭제 → `CLIENT_URL/auth/callback?withdrawn=1`
4. 다른 계정이면 삭제하지 않고 `CLIENT_URL/auth/callback?error=account_mismatch&intent=withdraw` (카카오 오류는 `error=kakao_failed&intent=withdraw`)

개발용 계정(`POST /auth/dev-login`)은 카카오 연결이 없어 1단계에서 바로 삭제하고 `{"redirect_url": null}`.

### POST /me/events
`{"activity_id": 7}` (활동의 일정명·날짜·시간·장소·세부 일정을 복사. 활동별로 따로 담김) 또는
`{"activity_id": 5, "session_ids": [11, 13]}` 는 세부 일정이 있는 활동에서 **고른 세부 일정만** 담는다(`session_ids` 는 그 활동의 `sessions[].id`, 생략하면 전체. 기간은 고른 줄의 가장 이른 날~가장 늦은 날이고 달력에는 고른 줄만 나온다. 다른 활동의 id·빈 목록·세부 일정이 없는 활동에 보내면 422. 같은 활동은 한 번만 담기므로 이미 담았으면 `session_ids` 없이 보내면 그 일정이 그대로 돌아오고, `session_ids` 를 보내면 **담은 세부 일정을 그 선택으로 바꾼다**(200, 같은 일정 id, 기간도 다시 계산). 전부 빼려면 `DELETE`. 담은 일정 응답의 `session_ids` 와 공지 응답 활동의 `saved_session_ids`(로그인·담은 활동·세부 일정 있을 때만, 아니면 null)가 담긴 세부 일정 id 다 — 선택창에서 체크해 두는 데 쓴다. 세부 일정 id 를 저장하기 전에 담은 일정은 전체를 담은 것으로 본다). `{"post_id": 12}` (`schedule_activity_id` 의 활동이 담긴다 = `{"activity_id": …}`와 같은 일정. 없으면 공지 제목·마감일 자동) 또는 `{"title":"스터디","start_date":"2026-12-01","end_date":null,"memo":null}`. 새로 만들면 201, 이미 담은 활동/공지면 200과 기존 일정. 날짜가 없는 활동은 422.

담은 일정은 `/schedule/month`·`/schedule/upcoming`·`/home` 에 나온다. 활동에 세부 일정(`sessions`)이 있으면 **세부 일정마다 한 줄**(같은 `id`)이 나오고, 각 줄에 `buildings`·`campus_wide`·`alert_kind` 와 세부 일정의 제목 **`session_label`**(없으면 `null`)이 붙는다. `title` 은 일정(활동) 제목 그대로이고 `session_label` 은 줄마다 따로 붙는 보조 제목이다. 이전 버전의 `phase` 필드는 삭제됐다. D-n 알림은 일정의 시작일에 보내고, 기간 일정(`end_date`가 있는 일정)은 끝나는 날에도 한 번 더 보낸다.

### DELETE /me/events/{id}
담은 일정을 삭제한다(204). 없거나 내 일정이 아니면 404. 이전 버전의 `?phase=` 쿼리는 삭제됐다.

### GET /buildings — 건물 소식(alerts)
각 건물에 `alerts` 배열이 추가된다: `{kind, post_id, title, activity_title, start_date, end_date, start_time, end_time, location, active}`. `kind` 는 `power|water|network|construction|event`, `title` 은 공지 제목, `active` 는 오늘이 기간 안인지(false면 곧 시작할 소식). **지금 진행 중이거나 30일 안에 시작하는 것만** 날짜순으로 나온다. 건물별 세부 일정(단수 등)의 `buildings` 로 건물에 붙는다.

### GET /campus/alerts
캠퍼스 소식을 날짜순 배열로 돌려준다: **본교 전체 소식 + 모든 건물의 소식**(오늘 진행 중이거나 30일 안에 시작하는 것) 중 **행사·단수·정전만**(공사·개방·인터넷은 건물별 소식에만 나온다. 표시 종류는 `shared/manual_data.py` 의 `CAMPUS_ALERT_KINDS`). 같은 소식이 여러 건물에 붙어 있어도 한 번만 나오고, **같은 소식이 재공지 등으로 여러 공지에 있으면(종류·시작·종료일·시각·대상 범위가 같음, 행사는 활동 제목(공백·기호 무시)도 같음) 가장 최근에 게시된 공지의 것만** 나온다. 정전·단수·개방 같은 시설 소식은 제목이 달라도(예: '열람실 24시간 개방' / '열람실 24시간 운영') 같은 날·시각·범위면 같은 소식이다. 대상 범위가 다른 줄(본교 전체 줄과 특정 건물 줄)은 별개의 정보라 합치지 않는다. 각 항목에 `campus_wide`(본교 전체 대상이면 true)와 `buildings`(`[{id,name}]` 이 소식이 붙은 건물, 본교 전체면 빈 배열)가 있어 어느 건물 소식인지 알 수 있다. `GET /buildings` 의 `alerts` 도 같은 항목 형식이며 `buildings` 가 함께 들어 있다. 비로그인도 가능.

### PUT /users/me/profile
`{"affiliation":"undergrad","major":"컴퓨터학부","enrollment_status":"enrolled","grade":3,"dorm_resident":false,"international_student":false,"shuttle_user":false}`

학년은 1~5(5=초과학기)이고 재학·휴학 중인 학부생만 저장한다(대학원생·교직원·졸업생은 null). 교직원은 `major`(소속 부서)를 저장하지 않는다. `profile_completed`: 교직원은 항상 true, 학생은 전공 필수 + 재학·휴학 학부생은 학년까지.

### 푸시 구독 (프론트)
1. `GET /push/vapid-key` → `public_key`로 `registration.pushManager.subscribe({userVisibleOnly:true, applicationServerKey})`
2. 결과 `subscription.toJSON()` 그대로 `POST /push/subscriptions`
3. service worker `push` 이벤트에서 `event.data.json()` = `{title, body, url, tag}` 로 알림 표시, `notificationclick`에서 `url` 열기.

### 내부(크롤러) 입력
| 엔드포인트 | 본문 |
|---|---|
| `POST /internal/posts/filter-new` | `{"items":[{"channel_key","external_id"}]}` → 아직 없는 것만 `new` 로 반환 |
| `POST /internal/posts` | `shared/schemas/ingest.py` 의 `PostIn` (분석 결과 `analysis` 포함). `(channel_key, external_id)` 기준 upsert |
| `PUT /internal/meals` | `MealsIn` |
| `PUT /internal/academic-events` | `AcademicEventsIn` |
| `POST /internal/crawl-runs` | `CrawlRunIn` |
| `POST /internal/reminders/run` | (본문 없음) 일정 D-n 알림 실행 |
