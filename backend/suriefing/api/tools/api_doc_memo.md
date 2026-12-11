## 주요 요청/응답 메모

### GET /posts
쿼리: `channel`(채널 key), `sort`(`importance`\|`latest`\|`deadline`), `q`, `building_id`, `page`(1~), `size`(1~100)
```json
{"items":[{"id":12,"channel":{"key":"dorm","name":"기숙사"},"title":"동계방학 기숙사 잔류 신청 안내",
  "summary":"방학 중 거주 희망자는 기간 내 신청","category":"기숙사","importance":"required",
  "posted_at":"2026-11-25T15:00:00Z","deadline":"2026-11-30","d_day":3,"url":"https://…","is_new":true,
  "is_pinned":false,"has_attachment":false,"buildings":[{"id":14,"name":"기숙사"}],"matches_me":true,"saved":false,"saved_event_id":null,"is_read":false}],
 "total":120,"page":1,"size":20}
```
로그인하지 않으면 `matches_me`·`saved`·`saved_event_id`·`is_read` 는 null. `saved_event_id` 는 일정에 담았을 때 그 일정 id(`DELETE /me/events/{id}` 에 사용), `is_read` 는 상세를 열어 `PUT /posts/{id}/read` 로 기록한 공지.

`importance`: `urgent`(긴급) `required`(필수) `recommended`(권장) `normal`(일반). 홈의 `중요` 배지는 urgent/required에 붙이는 것을 권장.

### GET /home
```json
{"date":"2026-11-27","nickname":"수원이","new_count":2,"deadline_week_count":5,
 "top_deadline":{"post_id":79,"title":"…","d_day":2},
 "upcoming_events":[{"id":3,"kind":"academic","title":"학기말고사","start_date":"2026-12-08","end_date":"2026-12-14","d_day":11}],
 "today_meals":[{"key":"student","name":"학생식당","location":"종합강의동","meals":[{"meal_type":"lunch","label":"중식","corner":"Little Kitchen","menu":["장칼국수","…"],"start_time":"11:00","end_time":"14:00","price":6500}]}]}
```

### POST /me/events
`{"post_id": 12}` (제목·날짜 자동) 또는 `{"title":"스터디","start_date":"2026-12-01","end_date":null,"memo":null}`. 새로 만들면 201, 이미 담은 공지면 200과 기존 일정.

### PUT /users/me/profile
`{"affiliation":"undergrad","major":"컴퓨터학부","enrollment_status":"enrolled","grade":3,"dorm_resident":false,"international_student":false,"shuttle_user":false}`

### 푸시 구독 (프론트)
1. `GET /push/vapid-key` → `public_key`로 `registration.pushManager.subscribe({userVisibleOnly:true, applicationServerKey})`
2. 결과 `subscription.toJSON()` 그대로 `POST /push/subscriptions`
3. service worker `push` 이벤트에서 `event.data.json()` = `{title, body, url, tag}` 로 알림 표시, `notificationclick`에서 `url` 열기.

### 내부(크롤러) 입력
| 엔드포인트 | 본문 |
|---|---|
| `POST /internal/posts/filter-new` | `{"items":[{"channel_key","external_id"}]}` → 아직 없는 것만 `new` 로 반환 |
| `POST /internal/posts` | `shared/schemas/ingest.py` 의 `PostIn` (분석 결과 `analysis` 포함). `(channel_key, external_id)` 기준 upsert, 신규면 푸시 예약 |
| `PUT /internal/meals` | `MealsIn` |
| `PUT /internal/academic-events` | `AcademicEventsIn` |
| `POST /internal/crawl-runs` | `CrawlRunIn` |
| `POST /internal/reminders/run` | (본문 없음) 일정 D-n 알림 실행 |
