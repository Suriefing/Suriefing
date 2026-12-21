"""과거 공지 일괄 수집·분석(최초 1회용). 사이트의 지난 글을 쪽별로 모아 Message Batches(+프롬프트 캐시)로 분석하고 운영 DB 에 넣는다.

  uv run python -m suriefing.crawler.backfill scan --list-only      # 기간 내 글이 빠짐없이 잡히는지 확인(본문·AI 없음, 무료)
  uv run python -m suriefing.crawler.backfill scan --limit 3        # 채널마다 3건만 본문 수집(시험)
  uv run python -m suriefing.crawler.backfill submit --limit 5      # 5건만 배치 제출(시험)
  uv run python -m suriefing.crawler.backfill apply --wait          # 배치가 끝나길 기다렸다가 운영 DB 에 저장
  uv run python -m suriefing.crawler.backfill scan && ... submit && ... apply --wait   # 전체
  uv run python -m suriefing.crawler.backfill scan --include-existing   # 이미 있는 글까지 전부 다시 분석·덮어쓰기(본문도 다시 수집)
  uv run python -m suriefing.crawler.backfill reanalyze                # 이미 수집한 본문으로 분석만 다시(그다음 submit → apply)
  uv run python -m suriefing.crawler.backfill submit --no-images       # 본문 이미지를 쓰지 않고 텍스트만 분석(기본은 scan 이 저장한 이미지 주소의 이미지도 함께 분석)
  uv run python -m suriefing.crawler.backfill scan --only-missing       # 운영 DB 에는 있고 로컬 상태 파일에는 없는 글만 본문 수집(덮어쓰기 분석 대상에 추가)

API_BASE_URL / INTERNAL_API_KEY(운영 서버)와 ANTHROPIC_API_KEY 는 .env 에서 읽는다. 진행 상태는 data/backfill/state.json 에 저장되어 중간에 끊겨도 이어진다.
"""
import argparse
import sys
import time
from datetime import date
from pathlib import Path

import anthropic

from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.backfill import apply as apply_step
from suriefing.crawler.backfill import batch as batch_step
from suriefing.crawler.backfill.scan import scan_channel
from suriefing.crawler.backfill.state import DEFAULT_PATH, State
from suriefing.crawler.base import PostSource
from suriefing.crawler.http import Fetcher
from suriefing.crawler.sources import REGISTRY
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger

logger = getLogger(__name__)
POST_SOURCES = [k for k, v in REGISTRY.items() if issubclass(v, PostSource)]


def _claude() -> anthropic.Anthropic:
    if not settings.anthropic_api_key:
        sys.exit('ANTHROPIC_API_KEY 가 .env 에 없습니다.')
    return anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=settings.ai_timeout)


def cmd_scan(args, state: State) -> int:
    keys = [k.strip() for k in args.only.split(',')] if args.only else POST_SOURCES
    bad = [k for k in keys if k not in POST_SOURCES]
    if bad:
        sys.exit(f'알 수 없는 채널: {bad} (사용 가능: {POST_SOURCES})')
    if args.only_missing and args.include_existing:
        sys.exit('--only-missing 과 --include-existing 은 함께 쓸 수 없습니다(전자는 상태 파일에 없는 글만, 후자는 전부 다시 수집).')
    since, until = date.fromisoformat(args.since), date.fromisoformat(args.until) if args.until else None
    fetcher, api = Fetcher(), ApiClient()
    reports = []
    try:
        for key in keys:
            logger.info('[%s] 목록 훑기 시작 (%s ~ %s)', key, since, until or '현재')
            reports.append(scan_channel(REGISTRY[key](fetcher), api, state, since=since, until=until, max_pages=args.max_pages,
                                        list_only=args.list_only, limit=args.limit, include_existing=args.include_existing,
                                        only_missing=args.only_missing))
    finally:
        fetcher.close()
        api.close()
        if not args.list_only:
            state.save()
    print(f'\n기간 {since} ~ {until or "현재"}   (운영 서버: {settings.api_base_url})')
    print(f'{"채널":<20}{"쪽수":>5}{"기간내":>7}{"이미있음":>8}{"신규":>6}{"이번수집":>8}  {"가장 오래된 글":<12}{"끝까지?":>6}')
    for r in reports:
        print(f'{r.channel:<20}{r.pages:>5}{r.in_range:>7}{r.existing:>8}{r.new:>6}{r.collected:>8}  {str(r.oldest or "-"):<12}{"예" if r.reached_start else "아니오(--max-pages 부족)":>6}')
    print(f'합계: 기간 내 {sum(r.in_range for r in reports)}건, 신규 {sum(r.new for r in reports)}건, 본문 수집 {sum(r.collected for r in reports)}건'
          + (f', 본문 실패 {sum(r.body_failed for r in reports)}건' if any(r.body_failed for r in reports) else ''))
    if args.only_missing:
        print(f'(--only-missing: 운영 DB 에 있는데 상태 파일에 없던 글만 수집. 이미 상태 파일에 있어 건너뜀 {sum(r.local_have for r in reports)}건 — '
              '이 글들은 reanalyze 로 분석만 다시 하세요)')
    if args.list_only:
        print('(--list-only: 목록만 확인했고 상태 파일에는 아무것도 추가하지 않았습니다)')
    return 0 if all(r.reached_start for r in reports) else 1


def cmd_submit(args, state: State) -> int:
    cids = batch_step.select_for_submit(state, args.limit)
    if not cids:
        print('제출할 글이 없습니다. 먼저 scan 을 실행하세요 (collected/failed 상태의 글만 제출합니다).')
        return 0
    chars = sum(len(state.posts[c]['content']) for c in cids)
    fetcher = None if args.no_images or not settings.ai_use_images else Fetcher()
    try:
        if fetcher:
            with_img = sum(1 for c in cids if state.posts[c].get('image_urls'))
            old = sum(1 for c in cids if 'image_urls' not in state.posts[c])
            print(f'본문 이미지도 함께 분석합니다: 이미지 주소가 있는 글 {with_img}건 (끄려면 --no-images).')
            if old:
                print(f'  ※ {old}건은 이미지 주소가 저장되기 전에 수집돼 텍스트만 분석됩니다. 이미지까지 쓰려면 scan --include-existing 으로 다시 수집하세요.')
        by_channel = {}
        for c in cids:
            by_channel[state.posts[c]['channel_key']] = by_channel.get(state.posts[c]['channel_key'], 0) + 1
        print(f'제출 대상 {len(cids)}건 {by_channel}, 본문 합계 {chars:,}자 ' + ('(배치 없이 바로 분석)' if args.no_batch else f'(배치 {-(-len(cids) // batch_step.BATCH_CHUNK)}개로 나눔)'))
        if args.dry_run:
            print('(--dry-run: 제출하지 않았습니다)')
            return 0
        if args.no_batch:
            print(f'배치 없이 바로 분석합니다(동시 {args.workers}건, 요금은 배치의 2배). 중간에 끊겨도 같은 명령으로 이어집니다.')
            batch_step.analyze_direct(state, _claude(), cids, args.workers, fetcher)
            _print_status(state)
            print('\n분석이 끝났습니다. 운영 DB 저장: apply')
            return 0
        ids = batch_step.submit(state, _claude(), cids, fetcher)
        print(f'제출 완료: {ids}\n처리에는 보통 1시간 안, 최대 24시간이 걸립니다. 진행 확인: status / 저장: apply --wait')
        return 0
    finally:
        if fetcher:
            fetcher.close()


def cmd_reanalyze(args, state: State) -> int:
    channels = [k.strip() for k in args.only.split(',')] if args.only else None
    bad = [k for k in channels or [] if k not in POST_SOURCES]
    if bad:
        sys.exit(f'알 수 없는 채널: {bad} (사용 가능: {POST_SOURCES})')
    n = state.reset_for_reanalysis(channels, limit=args.limit)
    state.save()
    print(f'{n}건을 분석 대기(collected, 덮어쓰기)로 되돌렸습니다. 본문은 다시 수집하지 않습니다.')
    print('다음: submit [--no-batch --workers 4] → apply   (운영 DB 에는 덮어쓰기로 저장됩니다)')
    return 0


def _print_status(state: State) -> None:
    print('글 상태:', dict(state.counts()) or '(비어 있음)')
    for b in state.batches:
        print(f'배치 {b["id"]}: {"완료" if b["done"] else b.get("status", "확인 전")} 요청 {b["requests"]}건 {b.get("counts", "")}')
    usage = {}
    for b in state.batches:
        for k, v in b.get('usage', {}).items():
            usage[k] = usage.get(k, 0) + v
    if usage:
        read, write, plain = usage.get('cache_read_input_tokens', 0), usage.get('cache_creation_input_tokens', 0), usage.get('input_tokens', 0)
        print(f'토큰: 입력 {plain:,} + 캐시읽기 {read:,} + 캐시쓰기 {write:,} / 출력 {usage.get("output_tokens", 0):,} '
              f'(입력 중 캐시 적중 {read / max(read + write + plain, 1):.0%})')


def cmd_status(args, state: State) -> int:
    batch_step.refresh(state, _claude())
    _print_status(state)
    return 0


def cmd_apply(args, state: State) -> int:
    client = _claude()
    while True:
        pending = batch_step.refresh(state, client)
        if not pending or not args.wait:
            break
        print(f'배치 {len(pending)}개 처리 중... 60초 뒤 다시 확인합니다 (Ctrl+C 로 중단해도 나중에 apply 로 이어집니다)')
        time.sleep(60)
    api = ApiClient()
    try:
        saved, skipped, failed = apply_step.save_analyzed(state, api, workers=args.workers)
    finally:
        api.close()
    _print_status(state)
    print(f'\n저장 {saved}건, 이미 있어서 건너뜀 {skipped}건, 저장 실패 {failed}건')
    if pending:
        print(f'아직 처리 중인 배치 {len(pending)}개가 있습니다. 끝난 뒤 apply 를 다시 실행하세요.')
    if state.with_status('failed'):
        print(f'분석 실패 {len(state.with_status("failed"))}건: submit 을 다시 실행하면 그 글만 재제출합니다 (사유는 state.json 의 error).')
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description='과거 공지 일괄 수집·분석(배치)')
    parser.add_argument('--state', default=str(DEFAULT_PATH), help=f'상태 파일 (기본 {DEFAULT_PATH})')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('scan', help='사이트 목록을 훑어 신규 글을 찾고 본문까지 수집')
    p.add_argument('--only', help=f'채널 key(쉼표 구분). 기본 전체: {",".join(POST_SOURCES)}')
    p.add_argument('--since', default='2026-01-01', help='이 날짜 이후 글만 (기본 2026-01-01)')
    p.add_argument('--until', help='이 날짜까지만 (기본 현재)')
    p.add_argument('--max-pages', type=int, default=300, help='채널당 최대 쪽수(안전장치, 기본 300)')
    p.add_argument('--list-only', action='store_true', help='목록과 신규 여부만 확인(본문 수집·상태 저장 없음)')
    p.add_argument('--limit', type=int, help='채널당 N건만 본문 수집(시험용)')
    p.add_argument('--include-existing', action='store_true',
                   help='운영 DB 에 이미 있는 글도 다시 분석해 덮어쓴다(제목·본문·AI 분석·활동 갱신. 푸시 알림은 가지 않음)')
    p.add_argument('--only-missing', action='store_true',
                   help='운영 DB 에는 있지만 로컬 상태 파일에는 없는 글만 본문을 수집한다(전체 재수집이 오래 걸릴 때. 덮어쓰기로 분석. '
                        '이미 상태 파일에 있는 글은 reanalyze 로 분석만 다시)')
    p.set_defaults(fn=cmd_scan)

    p = sub.add_parser('reanalyze', help='이미 수집한 글을 본문 재수집 없이 분석만 다시 하도록 되돌림(이후 submit → apply)')
    p.add_argument('--only', help=f'채널 key(쉼표 구분). 기본 전체: {",".join(POST_SOURCES)}')
    p.add_argument('--limit', type=int, help='최신 글부터 N건만(시험용)')
    p.set_defaults(fn=cmd_reanalyze)

    p = sub.add_parser('submit', help='수집한 글을 배치로 제출')
    p.add_argument('--limit', type=int, help='전체 N건만 제출(시험용, 채널을 골고루 섞음)')
    p.add_argument('--dry-run', action='store_true', help='대상만 보여 주고 제출하지 않음')
    p.add_argument('--no-images', action='store_true', help='본문 이미지를 분석에 쓰지 않고 텍스트만 보낸다(기본은 이미지도 함께 분석). 이미지 때문에 실패한 글을 다시 보낼 때도 쓴다')
    p.add_argument('--no-batch', action='store_true', help='배치를 쓰지 않고 바로 분석(요금 2배, 24시간 대기 없음). 끝나면 apply 만 실행')
    p.add_argument('--workers', type=int, default=4, help='--no-batch 일 때 동시 요청 수(기본 4)')
    p.set_defaults(fn=cmd_submit)

    p = sub.add_parser('status', help='배치 진행 상황 확인(끝난 배치의 결과는 상태 파일에 반영)')
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser('apply', help='끝난 배치의 분석 결과를 운영 DB 에 저장')
    p.add_argument('--wait', action='store_true', help='배치가 끝날 때까지 기다림')
    p.add_argument('--workers', type=int, default=1, help='이미 있는 글을 덮어쓰는 글을 동시에 보낼 개수(기본 1=차례로). 새로 만드는 글은 항상 차례로. 재분석 저장이 느릴 때 4 정도')
    p.set_defaults(fn=cmd_apply)

    args = parser.parse_args()
    return args.fn(args, State(args.state))


if __name__ == '__main__':
    sys.exit(main())
