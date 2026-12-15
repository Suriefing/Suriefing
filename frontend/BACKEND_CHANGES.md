# 백엔드 변경에 따른 프론트 수정 목록 (새 기능 2개)

> **이 파일은 임시 전달 문서입니다. 아래 수정을 모두 끝냈다면 이 파일(`frontend/BACKEND_CHANGES.md`)을 삭제하세요.**
> 이전 목록(활동 = 일정 하나 등)은 반영 완료되어 삭제되었고, 이번에는 새로 추가된 백엔드 기능 2개입니다.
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

## 정확도 참고
공지의 대상(`target`)은 AI 분석 결과라서, 과거 공지는 새 기준(`statuses`, 학년 `[4, 5]` 등)이 아직 반영되지 않은 것이 있습니다. 백엔드에서 과거 공지를 다시 분석해 반영하면 대상자 필터가 더 정확해집니다.

## 끝나면
위 1·2번을 모두 반영했다면 **이 파일을 삭제**하고 커밋하세요.
