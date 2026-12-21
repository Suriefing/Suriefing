"""1단계: 학교 사이트 게시판을 쪽 단위로 훑어 기간 내 공지를 모으고, 운영 DB에 없는 글만 본문까지 수집한다."""
from dataclasses import dataclass
from datetime import date

from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.backfill.state import State, custom_id
from suriefing.crawler.base import PostSource, RawPost
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import PostKey
from suriefing.shared.time_utils import KST

logger = getLogger(__name__)

FILTER_CHUNK = 200   # filter-new 한 번에 보내는 글 수


@dataclass
class ScanReport:
    channel: str
    pages: int = 0
    in_range: int = 0        # 기간 내 글(고정 공지 포함, 중복 제거)
    existing: int = 0        # 이미 운영 DB에 있음
    new: int = 0             # 새로 넣을 글
    collected: int = 0       # 이번 실행에서 본문까지 수집
    oldest: date | None = None
    newest: date | None = None
    reached_start: bool = False   # 기간 시작일보다 오래된 글까지 내려가 봤는가(= 끝까지 훑었다는 증거)
    body_failed: int = 0
    local_have: int = 0      # (--only-missing) 운영 DB 에 있고 로컬 상태 파일에도 이미 있어서 건너뛴 글


def _day(post: RawPost) -> date:
    return post.posted_at.astimezone(KST).date()


def collect_range(source: PostSource, since: date, until: date | None, max_pages: int) -> tuple[list[RawPost], ScanReport]:
    """목록을 1쪽부터 넘기며 [since, until] 기간의 글을 모은다(최신순). 고정 공지는 모든 쪽에 반복되므로 id 로 중복을 제거한다.
    일반 글은 최신순이라, 한 쪽의 가장 최신 일반 글이 since 보다 오래되면 더 내려갈 필요가 없다."""
    rep, seen, found = ScanReport(source.key), set(), []
    for page in range(1, max_pages + 1):
        posts = source.list_page(page)
        rep.pages = page
        regular = [p for p in posts if not p.is_pinned]
        for p in posts:
            if p.external_id in seen:
                continue
            seen.add(p.external_id)
            if _day(p) >= since and (until is None or _day(p) <= until):
                found.append(p)
        if not regular:                                   # 빈 쪽 = 게시판의 끝
            rep.reached_start = True
            break
        if max(_day(p) for p in regular) < since:         # 이 쪽부터는 전부 기간 이전
            rep.reached_start = True
            break
        if page % 10 == 0:
            logger.info('[%s] %d쪽까지 확인 (기간 내 %d건)', source.key, page, len(found))
    rep.in_range = len(found)
    if found:
        rep.oldest, rep.newest = min(map(_day, found)), max(map(_day, found))
    return found, rep


def filter_new(api: ApiClient, channel: str, posts: list[RawPost]) -> list[RawPost]:
    """운영 DB 에 아직 없는 글만."""
    new_ids: set[str] = set()
    for i in range(0, len(posts), FILTER_CHUNK):
        chunk = posts[i:i + FILTER_CHUNK]
        new_ids |= {k.external_id for k in api.filter_new([PostKey(channel_key=channel, external_id=p.external_id, title=p.title, author=p.author, posted_at=p.posted_at) for p in chunk])}
    return [p for p in posts if p.external_id in new_ids]


def scan_channel(source: PostSource, api: ApiClient, state: State, *, since: date, until: date | None, max_pages: int,
                 list_only: bool, limit: int | None, include_existing: bool = False, only_missing: bool = False) -> ScanReport:
    found, rep = collect_range(source, since, until, max_pages)
    new = filter_new(api, source.key, found)
    rep.new, rep.existing = len(new), len(found) - len(new)
    if list_only:
        return rep
    if only_missing:
        # 운영 DB 에는 있는데 로컬 상태 파일에는 없는 글만(그 글은 덮어쓰기로 분석). 상태 파일에 이미 있는 글은 본문을 다시 받지 않는다.
        new_ids = {p.external_id for p in new}
        targets = [p for p in found if p.external_id not in new_ids]
        todo = [p for p in targets if custom_id(source.key, p.external_id) not in state.posts]
        rep.local_have = len(targets) - len(todo)
    else:
        targets = found if include_existing else new   # include_existing: 운영 DB 에 있는 글도 다시 분석해 덮어쓴다
        # 이미 수집한 글은 건너뜀(이어하기). 덮어쓰기 모드에서는 '덮어쓰기로 수집한' 글만 건너뛰고, 예전 일반 백필로 저장된 글은 다시 수집한다.
        todo = [p for p in targets if (prev := state.posts.get(custom_id(source.key, p.external_id))) is None
                or (include_existing and not prev.get('overwrite'))]
    if limit is not None:
        todo = todo[:limit]
    for i, raw in enumerate(todo, 1):
        try:
            content = source.fetch_body(raw)
        except Exception as e:   # 본문을 못 가져와도 제목만으로 분석한다(기존 크롤러와 같은 정책)
            rep.body_failed += 1
            logger.warning('[%s] 본문 수집 실패 (%s): %s', source.key, raw.title[:40], e)
            content = ''
        state.posts[custom_id(source.key, raw.external_id)] = dict(
            channel_key=source.key, external_id=raw.external_id, title=raw.title, url=raw.url, author=raw.author, content=content,
            has_attachment=raw.has_attachment, is_pinned=raw.is_pinned, posted_at=raw.posted_at.isoformat(), image_urls=raw.image_urls,
            status='collected', batch_id=None, analysis=None, error=None, overwrite=include_existing or only_missing)
        rep.collected += 1
        if i % 20 == 0:
            state.save()
            logger.info('[%s] 본문 수집 %d/%d', source.key, i, len(todo))
    state.save()
    return rep
