"""2단계: 수집한 글을 Message Batches 로 제출하고(50% 할인), 끝난 배치의 결과를 분석 결과로 바꿔 상태 파일에 기록한다.
시스템 프롬프트는 1시간 캐시를 건다(배치는 처리에 5분이 넘게 걸릴 수 있어 기본 5분 캐시로는 중간에 만료된다)."""
import itertools
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import anthropic
from anthropic import transform_schema
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request
from pydantic import ValidationError

from suriefing.crawler.ai.base import AnalysisInput
from suriefing.crawler.ai.parsing import AiResult, to_analysis
from suriefing.crawler.ai.prompt import SYSTEM_PROMPT, build_user_content, build_user_prompt
from suriefing.crawler.backfill.state import State
from suriefing.crawler.http import Fetcher
from suriefing.crawler.images import collect_images
from suriefing.crawler.pipeline import CHANNEL_NAMES
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.time_utils import to_utc_naive, utc_to_kst_date, utcnow

logger = getLogger(__name__)

BATCH_CHUNK = 2000   # 배치 하나에 담을 최대 요청 수 (API 한도는 10만 건/256MB)
BATCH_MAX_BYTES = 200 * 1024 * 1024   # 이미지를 싣는 배치는 크기 한도(256MB) 안에서 나눠 제출한다
SYSTEM = [{'type': 'text', 'text': SYSTEM_PROMPT, 'cache_control': {'type': 'ephemeral', 'ttl': '1h'}}]


def analysis_input(post: dict) -> AnalysisInput:
    posted = datetime.fromisoformat(post['posted_at'])
    return AnalysisInput(channel_key=post['channel_key'], channel_name=CHANNEL_NAMES.get(post['channel_key'], post['channel_key']),
                         title=post['title'], content=post['content'], posted_date=utc_to_kst_date(to_utc_naive(posted)),
                         has_attachment=post['has_attachment'])


def post_images(fetcher: Fetcher | None, post: dict) -> list:
    """글에 저장된 이미지 주소를 내려받아 AI 에 보낼 이미지로 만든다. fetcher 가 없으면(--no-images) 쓰지 않는다."""
    return collect_images(fetcher, post.get('image_urls') or []) if fetcher else []


def build_request(cid: str, post: dict, images: list | None = None) -> Request:
    """기존 ClaudeAnalyzer 와 같은 요청(모델·스키마·effort). 달라지는 것은 1시간 캐시와 배치뿐이다. images 가 있으면 본문 이미지도 함께 보낸다."""
    item = analysis_input(post)
    item.images = images or []
    return Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
        model=settings.anthropic_model, max_tokens=8192, system=SYSTEM,
        output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': transform_schema(AiResult)}},
        messages=[{'role': 'user', 'content': build_user_content(item)}]))


def select_for_submit(state: State, limit: int | None) -> list[str]:
    """제출할 custom_id. 시험(limit)에서는 채널이 골고루 섞이도록 채널별로 번갈아 고른다."""
    by_channel: dict[str, list[str]] = {}
    for cid, p in state.posts.items():
        if p['status'] in ('collected', 'failed'):
            by_channel.setdefault(p['channel_key'], []).append(cid)
    mixed = [c for c in itertools.chain.from_iterable(itertools.zip_longest(*by_channel.values())) if c]
    return mixed[:limit] if limit is not None else mixed


def submit(state: State, client: anthropic.Anthropic, cids: list[str], fetcher: Fetcher | None = None) -> list[str]:
    """fetcher 를 주면 글마다 저장된 이미지 주소를 내려받아 함께 보낸다. 요청 수나 용량(이미지 포함)이 한도에 닿으면 배치를 나눈다."""
    ids: list[str] = []
    chunk: list[tuple[str, Request]] = []
    size = 0

    def flush() -> None:
        nonlocal chunk, size
        if not chunk:
            return
        batch = client.messages.batches.create(requests=[r for _, r in chunk])
        for c, _ in chunk:
            state.posts[c].update(status='submitted', batch_id=batch.id, error=None)
        state.batches.append(dict(id=batch.id, created_at=utcnow().isoformat(), requests=len(chunk), done=False, usage={}))
        state.save()   # 제출 직후 저장: 이후 스크립트가 죽어도 batch id 를 잃지 않는다
        logger.info('배치 제출: %s (%d건)', batch.id, len(chunk))
        ids.append(batch.id)
        chunk, size = [], 0

    for n, c in enumerate(cids, 1):
        req = build_request(c, state.posts[c], post_images(fetcher, state.posts[c]))
        req_bytes = len(json.dumps(req['params'], ensure_ascii=False, default=str))
        if chunk and (len(chunk) >= BATCH_CHUNK or size + req_bytes > BATCH_MAX_BYTES):
            flush()
        chunk.append((c, req))
        size += req_bytes
        if fetcher and n % 50 == 0:
            logger.info('요청 준비(이미지 수집) %d/%d', n, len(cids))
    flush()
    return ids


def refresh(state: State, client: anthropic.Anthropic) -> list[dict]:
    """열린 배치의 상태를 갱신하고, 끝난 배치의 결과를 처리한다. 아직 처리 중인 배치 목록을 돌려준다."""
    pending = []
    for b in state.batches:
        if b['done']:
            continue
        info = client.messages.batches.retrieve(b['id'])
        b['status'], b['counts'] = info.processing_status, info.request_counts.model_dump()
        if info.processing_status != 'ended':
            pending.append(b)
            continue
        b['usage'] = _process_results(state, client, b['id'])
        b['done'] = True
        state.save()
    state.save()
    return pending


def _fail(post: dict, reason: str) -> None:
    post.update(status='failed', error=reason)


def _record(post: dict, msg, usage: Counter) -> None:
    """응답 메시지 한 건을 분석 결과로 바꿔 글에 기록한다(배치·바로 실행 공통)."""
    for k in ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'):
        usage[k] += getattr(msg.usage, k, 0) or 0
    text = next((c.text for c in msg.content if c.type == 'text'), '')
    if msg.stop_reason in ('refusal', 'max_tokens') or not text:
        _fail(post, f'응답 없음(stop_reason={msg.stop_reason})')
        return
    try:
        analysis = to_analysis(AiResult.model_validate_json(text), analysis_input(post), f'claude:{settings.anthropic_model}')
    except ValidationError as e:
        _fail(post, f'스키마 검증 실패: {e.errors()[0]["msg"]}')
        return
    post.update(status='analyzed', analysis=analysis.model_dump(mode='json'), error=None)


def analyze_direct(state: State, client: anthropic.Anthropic, cids: list[str], workers: int = 4, fetcher: Fetcher | None = None) -> dict:
    """배치를 쓰지 않고 바로 분석한다(요금은 배치의 2배, 대신 기다릴 필요 없이 끝난다). 요청 내용은 배치와 같고 1시간 캐시도 걸린다.
    상태 파일에는 완료된 배치처럼 한 줄 기록해 status 에서 토큰 사용량을 볼 수 있다."""
    usage, done = Counter(), 0

    def call(cid: str):
        post = state.posts[cid]
        images = post_images(fetcher, post)
        try:
            return cid, client.messages.create(**dict(build_request(cid, post, images)['params']))
        except anthropic.BadRequestError as e:
            if not images:
                raise
            logger.warning('이미지 포함 요청이 거절돼 텍스트만으로 다시 분석 [%s]: %s', post['title'][:40], e)
            return cid, client.messages.create(**dict(build_request(cid, post)['params']))

    entry = dict(id=f'direct-{utcnow():%Y%m%d%H%M%S}', created_at=utcnow().isoformat(), requests=len(cids), done=True, status='direct', usage={})
    state.batches.append(entry)
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(call, c): c for c in cids}
        for f in as_completed(futures):
            cid = futures[f]
            try:
                _, msg = f.result()
                _record(state.posts[cid], msg, usage)
            except Exception as e:   # 한 건 실패가 전체를 멈추지 않는다 → failed 로 남기고 submit 을 다시 하면 재시도
                _fail(state.posts[cid], f'호출 실패: {type(e).__name__}: {e}')
            done += 1
            entry['usage'] = dict(usage)
            if done % 20 == 0:
                state.save()
                logger.info('분석 %d/%d', done, len(cids))
    state.save()
    logger.info('바로 분석 완료 %d건, 토큰 %s', len(cids), dict(usage))
    return dict(usage)


def _process_results(state: State, client: anthropic.Anthropic, batch_id: str) -> dict:
    usage, outcome = Counter(), Counter()
    for r in client.messages.batches.results(batch_id):   # 순서가 섞여 오므로 custom_id 로 찾는다
        post = state.posts.get(r.custom_id)
        if post is None:
            continue
        result = r.result
        outcome[result.type] += 1
        if result.type != 'succeeded':
            detail = getattr(getattr(result, 'error', None), 'error', None)
            _fail(post, f'{result.type}: {getattr(detail, "message", "") or ""}'.strip(': '))
            continue
        _record(post, result.message, usage)
    logger.info('배치 %s 결과: %s, 토큰 %s', batch_id, dict(outcome), dict(usage))
    return dict(usage)
