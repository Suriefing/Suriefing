# API 명세

서버 실행 후 **`/docs`(Swagger UI)**, **`/openapi.json`** 에서 요청/응답 스키마 전체를 볼 수 있다(프론트 타입 생성용). 이 문서는 엔드포인트 개요다.

- 인증: `Authorization: Bearer <JWT>` (Kakao 로그인 후 발급). 🔓 = 토큰이 있으면 개인화, 없어도 동작.
- 내부(크롤러): `X-API-Key: <INTERNAL_API_KEY>`. 일반 사용자/프론트는 사용하지 않는다.
- 시각은 UTC(`Z`), 날짜는 `YYYY-MM-DD`(KST 기준). `d_day`는 오늘=0, 지난 날짜는 음수.
- 오류: `{"detail": "메시지"}` + HTTP 상태코드(401 로그인 필요, 404, 422 검증 실패).

