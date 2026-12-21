"""공지 파이프라인: 목록 수집 → 신규 판별 → 본문 수집 → AI 분석 → API 저장."""
from datetime import timedelta

from suriefing.crawler.ai.base import AnalysisInput, Analyzer
from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.base import PostSource
from suriefing.crawler.images import collect_images
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import PostIn, PostKey
from suriefing.shared.time_utils import today_kst, utc_to_kst_date, to_utc_naive

logger = getLogger(__name__)

# 이 채널 key → 화면 표시명 (AI 프롬프트에 채널 맥락을 주기 위함)
CHANNEL_NAMES = {'notice_main': '통합공지', 'notice_scholarship': '대출·장학 공지', 'notice_job': '취업 공지', 'notice_grad': '대학원 공지',
                 'dorm': '기숙사 공지', 'library': '중앙도서관 공지', 'dsml': 'DS&ML센터 공지'}


def run_post_source(source: PostSource, api: ApiClient, analyzer: Analyzer, limit: int | None = None) -> tuple[int, int]:
    """(수집한 목록 수, 신규 저장 수). 목록 수집이 실패하면 예외를 그대로 올린다. limit 이 있으면 신규 중 최신 limit 건만 처리(테스트용)."""
    raws = source.list_posts()
    new_keys = {k.external_id for k in api.filter_new([PostKey(channel_key=source.key, external_id=r.external_id, title=r.title, author=r.author, posted_at=r.posted_at) for r in raws])}
    todo = [r for r in raws if r.external_id in new_keys]
    if settings.crawler_max_age_days:
        oldest = today_kst() - timedelta(days=settings.crawler_max_age_days)
        fresh = [r for r in todo if utc_to_kst_date(to_utc_naive(r.posted_at)) >= oldest]
        if len(fresh) != len(todo):
            logger.info('[%s] %d일보다 오래된 글 %d건은 건너뜀', source.key, settings.crawler_max_age_days, len(todo) - len(fresh))
        todo = fresh
    if limit is not None:
        todo = todo[:limit]
    logger.info('[%s] 신규 %d건 / 목록 %d건', source.key, len(todo), len(raws))

    created = failed = 0
    for raw in reversed(todo):  # 오래된 글부터 저장해야 id 순서가 시간순
        try:
            content = source.fetch_body(raw)
        except Exception as e:  # 본문을 못 가져와도 제목만으로 저장/분석한다
            logger.warning('[%s] 본문 수집 실패 (%s): %s', source.key, raw.title[:40], e)
            content = ''
        images = collect_images(source.fetcher, raw.image_urls) if raw.image_urls else []   # 본문 이미지(포스터·일정표)도 같이 분석한다
        if raw.image_urls:
            logger.info('[%s] 이미지 %d장 중 %d장을 분석에 사용', source.key, len(raw.image_urls), len(images))
        analysis = analyzer.analyze(AnalysisInput(
            channel_key=source.key, channel_name=CHANNEL_NAMES.get(source.key, source.key), title=raw.title, content=content,
            posted_date=utc_to_kst_date(to_utc_naive(raw.posted_at)), has_attachment=raw.has_attachment, images=images))
        logger.info('[%s] 분석 완료 [%s] %s → %s/%s 마감=%s', source.key, analysis.model, raw.title[:30],
                    analysis.category.value, analysis.importance.value, analysis.deadline)
        try:
            res = api.upsert_post(PostIn(
                channel_key=source.key, external_id=raw.external_id, title=raw.title, url=raw.url, author=raw.author, content=content,
                has_attachment=raw.has_attachment, is_pinned=raw.is_pinned, posted_at=raw.posted_at, analysis=analysis))
            created += res.created
        except Exception as e:
            failed += 1
            logger.error('[%s] 저장 실패 (%s): %s', source.key, raw.title[:40], e)
    if failed:
        raise RuntimeError(f'{failed}건 저장 실패')
    return len(raws), created
