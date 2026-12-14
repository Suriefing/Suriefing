"""크롤러 실행: uv run python -m suriefing.crawler [--only dorm,library] [--limit 1] [--reminders]

GitHub Actions(crawler.yml, 외부 cronjob.org 가 호출)에서 이 명령을 실행한다. 한 소스가 실패해도 나머지는 계속 진행하며,
실패가 하나라도 있으면 종료 코드 1로 끝나 Actions에서 실패로 표시된다.
"""
import argparse
import sys

from suriefing.crawler.ai.factory import create_analyzer
from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.base import DataSource, PostSource
from suriefing.crawler.http import Fetcher
from suriefing.crawler.pipeline import run_post_source
from suriefing.crawler.sources import REGISTRY
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import CrawlRunIn
from suriefing.shared.time_utils import utcnow

logger = getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(description='Suriefing 크롤러')
    parser.add_argument('--only', help='실행할 소스 키(쉼표 구분). 기본: .env의 CRAWLER_SOURCES')
    parser.add_argument('--limit', type=int, help='공지 소스당 신규 최신 N건만 처리(테스트용). 나머지는 다음 실행 때 처리된다')
    parser.add_argument('--reminders', action='store_true', help='크롤링 후 일정 D-n 푸시 알림도 실행')
    args = parser.parse_args()

    keys = [k.strip() for k in args.only.split(',')] if args.only else settings.crawler_source_list
    unknown = [k for k in keys if k not in REGISTRY]
    if unknown:
        logger.error('알 수 없는 소스: %s (사용 가능: %s)', unknown, list(REGISTRY))
        return 2

    logger.info('크롤러 시작: %s (AI=%s)', keys, settings.ai_provider)
    fetcher, api, analyzer = Fetcher(), ApiClient(), create_analyzer()
    failures = 0
    for key in keys:
        started, fetched, created, error = utcnow(), 0, 0, None
        try:
            source = REGISTRY[key](fetcher)
            if isinstance(source, PostSource):
                fetched, created = run_post_source(source, api, analyzer, args.limit)
            elif isinstance(source, DataSource):
                fetched = created = source.run(api)
            logger.info('[%s] 완료: 수집 %d, 저장/갱신 %d', key, fetched, created)
        except Exception as e:  # 소스 하나의 실패가 전체를 막지 않게 한다
            failures += 1
            error = f'{type(e).__name__}: {e}'
            logger.error('[%s] 실패: %s', key, error, exc_info=True)
        api.record_run(CrawlRunIn(source=key, status='failed' if error else 'success', fetched=fetched, created=created,
                                  error=error, started_at=started))

    try:   # 새 공지 푸시: 글을 하나씩 저장할 때가 아니라 크롤링이 모두 끝난 뒤 한 번에(2건 이상이면 한 통으로 묶인다)
        logger.info('새 공지 알림 실행 요청: %s', api.notify_new_posts())
    except Exception as e:
        logger.warning('새 공지 알림 요청 실패: %s', e)
    if args.reminders:
        logger.info('일정 알림 실행 요청: %s', api.run_reminders())
    fetcher.close()
    api.close()
    logger.info('크롤러 종료: 성공 %d / 실패 %d', len(keys) - failures, failures)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
