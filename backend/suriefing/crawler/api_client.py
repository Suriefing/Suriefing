"""크롤러 → FastAPI 서버 데이터 입력 클라이언트."""
import httpx

from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import (AcademicEventsIn, CrawlRunIn, FilterNewIn, FilterNewOut, MealsIn, PostIn,
                                             PostKey, PostUpsertOut)

logger = getLogger(__name__)


class ApiClient:
    def __init__(self) -> None:
        self._client = httpx.Client(base_url=settings.api_base_url.rstrip('/'), headers={'X-API-Key': settings.internal_api_key}, timeout=60)

    def _post(self, method: str, path: str, body) -> dict:
        res = self._client.request(method, path, content=body.model_dump_json() if body is not None else None,
                                   headers={'Content-Type': 'application/json'})
        res.raise_for_status()
        return res.json()

    def filter_new(self, keys: list[PostKey]) -> list[PostKey]:
        return FilterNewOut(**self._post('POST', '/internal/posts/filter-new', FilterNewIn(items=keys))).new

    def upsert_post(self, post: PostIn) -> PostUpsertOut:
        return PostUpsertOut(**self._post('POST', '/internal/posts', post))

    def put_meals(self, meals: MealsIn) -> dict:
        return self._post('PUT', '/internal/meals', meals)

    def put_academic_events(self, events: AcademicEventsIn) -> dict:
        return self._post('PUT', '/internal/academic-events', events)

    def record_run(self, run: CrawlRunIn) -> None:
        try:
            self._post('POST', '/internal/crawl-runs', run)
        except httpx.HTTPError as e:  # 이력 기록 실패가 크롤링을 막으면 안 된다
            logger.warning('크롤 이력 기록 실패: %s', e)

    def run_reminders(self) -> dict:
        return self._post('POST', '/internal/reminders/run', None)

    def notify_new_posts(self) -> dict:
        return self._post('POST', '/internal/notify/new-posts', None)

    def close(self) -> None:
        self._client.close()
