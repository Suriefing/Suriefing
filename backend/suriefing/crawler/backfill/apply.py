"""3단계: 분석이 끝난 글을 운영 API 로 저장한다. 저장 직전에 한 번 더 DB 를 확인해 이미 있는 글은 건드리지 않는다(단 scan --include-existing 으로 수집한 글은 덮어쓴다)."""
import time
from datetime import datetime

from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.backfill.scan import filter_new
from suriefing.crawler.backfill.state import State
from suriefing.crawler.base import RawPost
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import Analysis, PostIn

logger = getLogger(__name__)


PROGRESS_EVERY = 20   # 이 건수마다 진행 상황을 한 줄 출력


def save_analyzed(state: State, api: ApiClient, progress=print) -> tuple[int, int, int]:
    """(저장, 이미 있어서 건너뜀, 실패). 오래된 글부터 저장해 id 가 시간순이 되게 한다.
    새 공지 푸시는 게시 48시간이 지난 글에는 나가지 않으므로(PUSH_MAX_AGE_HOURS) 과거 글을 넣어도 알림이 가지 않는다."""
    todo = sorted(state.with_status('analyzed'), key=lambda p: p['posted_at'])
    saved = skipped = failed = 0
    total, started = len(todo), time.monotonic()
    if progress:
        progress(f'저장할 글 {total}건 (채널 {len({p["channel_key"] for p in todo})}개)')

    def report(force: bool = False) -> None:
        done = saved + skipped + failed
        if progress and total and (force or done % PROGRESS_EVERY == 0):
            elapsed = time.monotonic() - started
            eta = f', 남은 시간 약 {int(elapsed / done * (total - done))}초' if done and done < total else ''
            progress(f'[{done}/{total}] 저장 {saved} · 건너뜀 {skipped} · 실패 {failed} (경과 {int(elapsed)}초{eta})')

    by_channel: dict[str, list[dict]] = {}
    for p in todo:
        by_channel.setdefault(p['channel_key'], []).append(p)
    for channel, posts in by_channel.items():
        raws = [RawPost(external_id=p['external_id'], title=p['title'], url=p['url'], posted_at=datetime.fromisoformat(p['posted_at']))
                for p in posts]
        still_new = {r.external_id for r in filter_new(api, channel, raws)}
        for p in posts:
            if not p.get('overwrite') and p['external_id'] not in still_new:     # 그 사이 일반 크롤러가 넣었다 → 업데이트하지 않는다
                p['status'] = 'skipped'
                skipped += 1
                report()
                continue
            try:
                api.upsert_post(PostIn(
                    channel_key=channel, external_id=p['external_id'], title=p['title'], url=p['url'], author=p['author'], content=p['content'],
                    has_attachment=p['has_attachment'], is_pinned=p['is_pinned'], posted_at=datetime.fromisoformat(p['posted_at']),
                    analysis=Analysis.model_validate(p['analysis'])))
                p['status'] = 'saved'
                saved += 1
            except Exception as e:                    # 상태는 analyzed 로 남겨 두어 apply 를 다시 하면 재시도된다
                failed += 1
                p['error'] = f'저장 실패: {e}'
                logger.error('[%s] 저장 실패 (%s): %s', channel, p['title'][:40], e)
            if (saved + skipped + failed) % 50 == 0:
                state.save()
            report()
    state.save()
    report(force=True)
    return saved, skipped, failed
