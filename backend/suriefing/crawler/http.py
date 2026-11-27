"""크롤러 공용 HTTP 클라이언트: User-Agent/타임아웃/재시도/요청 간 대기(학교 서버 부하 방지)."""
import time

import httpx

from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger

logger = getLogger(__name__)


class Fetcher:
    def __init__(self) -> None:
        self._client = httpx.Client(
            headers={'User-Agent': settings.crawler_user_agent, 'Accept-Language': 'ko-KR,ko;q=0.9'},
            timeout=settings.crawler_timeout, follow_redirects=True,
            verify=True,
        )
        self._last = 0.0

    def _wait(self) -> None:
        gap = settings.crawler_request_delay - (time.monotonic() - self._last)
        if gap > 0:
            time.sleep(gap)
        self._last = time.monotonic()

    def get(self, url: str, *, params: dict | None = None, retries: int = 2) -> httpx.Response:
        for attempt in range(retries + 1):
            self._wait()
            try:
                res = self._client.get(url, params=params)
                res.raise_for_status()
                return res
            except httpx.HTTPError as e:
                if attempt == retries:
                    raise
                logger.warning('요청 재시도 %d/%d: %s (%s)', attempt + 1, retries, url, e)
                time.sleep(2 ** attempt)
        raise RuntimeError('unreachable')

    def get_text(self, url: str, **kw) -> str:
        return self.get(url, **kw).text

    def get_json(self, url: str, **kw):
        return self.get(url, **kw).json()

    def close(self) -> None:
        self._client.close()
