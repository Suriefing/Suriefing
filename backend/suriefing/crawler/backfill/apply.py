"""3단계: 분석이 끝난 글을 운영 API 로 저장한다. 저장 직전에 한 번 더 DB 를 확인해 이미 있는 글은 건드리지 않는다(단 scan --include-existing 으로 수집한 글은 덮어쓴다)."""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.backfill.scan import filter_new
from suriefing.crawler.backfill.state import State
from suriefing.crawler.base import RawPost
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import Analysis, PostIn

logger = getLogger(__name__)


PROGRESS_EVERY = 20   # 이 건수마다 진행 상황을 한 줄 출력


def _post_in(channel: str, p: dict) -> PostIn:
    return PostIn(channel_key=channel, external_id=p['external_id'], title=p['title'], url=p['url'], author=p['author'], content=p['content'],
                  has_attachment=p['has_attachment'], is_pinned=p['is_pinned'], posted_at=datetime.fromisoformat(p['posted_at']),
                  analysis=Analysis.model_validate(p['analysis']))


def _upsert(api: ApiClient, channel: str, p: dict) -> str | None:
    """글 하나를 저장한다. 실패하면 사유를, 성공하면 None. (여러 스레드에서 불러도 되도록 상태는 건드리지 않는다)"""
    try:
        api.upsert_post(_post_in(channel, p))
        return None
    except Exception as e:
        return str(e)


def save_analyzed(state: State, api: ApiClient, progress=print, workers: int = 1) -> tuple[int, int, int]:
    """(저장, 이미 있어서 건너뜀, 실패). 새 글은 오래된 글부터 차례로 저장해 id 가 시간순이 되게 한다.
    workers > 1 이면 이미 있는 글을 덮어쓰는 글(overwrite)만 그 개수만큼 동시에 보낸다(새로 만드는 글은 순서·중복 정리 때문에 항상 차례로).
    새 공지 푸시는 게시 48시간이 지난 글에는 나가지 않으므로(PUSH_MAX_AGE_HOURS) 과거 글을 넣어도 알림이 가지 않는다."""
    todo = sorted(state.with_status('analyzed'), key=lambda p: p['posted_at'])
    saved = skipped = failed = 0
    total, started = len(todo), time.monotonic()
    if progress:
        progress(f'저장할 글 {total}건 (채널 {len({p["channel_key"] for p in todo})}개' + (f', 덮어쓰기는 동시 {workers}건' if workers > 1 else '') + ')')

    def report(force: bool = False) -> None:
        done = saved + skipped + failed
        if progress and total and (force or done % PROGRESS_EVERY == 0):
            elapsed = time.monotonic() - started
            eta = f', 남은 시간 약 {int(elapsed / done * (total - done))}초' if done and done < total else ''
            progress(f'[{done}/{total}] 저장 {saved} · 건너뜀 {skipped} · 실패 {failed} (경과 {int(elapsed)}초{eta})')

    def finish(channel: str, p: dict, error: str | None) -> None:
        """결과를 상태와 집계에 기록한다(항상 메인 스레드에서 호출)."""
        nonlocal saved, failed
        if error is None:
            p['status'] = 'saved'
            saved += 1
        else:                                         # 상태는 analyzed 로 남겨 두어 apply 를 다시 하면 재시도된다
            failed += 1
            p['error'] = f'저장 실패: {error}'
            logger.error('[%s] 저장 실패 (%s): %s', channel, p['title'][:40], error)
        if (saved + skipped + failed) % 50 == 0:
            state.save()
        report()

    by_channel: dict[str, list[dict]] = {}
    for p in todo:
        by_channel.setdefault(p['channel_key'], []).append(p)
    ordered: list[tuple[str, dict]] = []      # 차례로 저장할 글(새 글, 또는 workers=1 이면 전부)
    parallel: list[tuple[str, dict]] = []     # 동시에 보낼 덮어쓰기 글
    for channel, posts in by_channel.items():
        raws = [RawPost(external_id=p['external_id'], title=p['title'], url=p['url'], posted_at=datetime.fromisoformat(p['posted_at']))
                for p in posts]
        still_new = {r.external_id for r in filter_new(api, channel, raws)}
        for p in posts:
            if not p.get('overwrite') and p['external_id'] not in still_new:     # 그 사이 일반 크롤러가 넣었다 → 업데이트하지 않는다
                p['status'] = 'skipped'
                skipped += 1
                report()
            elif workers > 1 and p.get('overwrite'):
                parallel.append((channel, p))
            else:
                ordered.append((channel, p))
    for channel, p in ordered:
        finish(channel, p, _upsert(api, channel, p))
    if parallel:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(_upsert, api, channel, p): (channel, p) for channel, p in parallel}
            for fut in as_completed(futures):
                channel, p = futures[fut]
                finish(channel, p, fut.result())
    state.save()
    report(force=True)
    return saved, skipped, failed
