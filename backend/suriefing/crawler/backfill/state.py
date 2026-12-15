"""backfill 진행 상태 파일(JSON). 단계마다 저장하므로 중간에 끊겨도 같은 명령을 다시 실행하면 이어진다.

글 한 건의 상태: collected(본문까지 수집) → submitted(배치 제출) → analyzed(분석 결과 받음) → saved(운영 DB 저장)
                 failed(분석 실패, 다시 submit 하면 재시도) / skipped(저장 직전에 이미 DB에 있어서 건너뜀)
"""
import json
import os
import re
from collections import Counter
from pathlib import Path

DEFAULT_PATH = Path('data/backfill/state.json')
_CUSTOM_ID_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}$')   # Batches API 의 custom_id 규칙


def custom_id(channel_key: str, external_id: str) -> str:
    cid = f'{channel_key}__{external_id}'
    if not _CUSTOM_ID_RE.match(cid):
        raise ValueError(f'배치 custom_id 규칙(영문·숫자·_-, 64자 이하)에 맞지 않음: {cid}')
    return cid


class State:
    def __init__(self, path: Path | str = DEFAULT_PATH) -> None:
        self.path = Path(path)
        self.posts: dict[str, dict] = {}     # custom_id → 글 정보
        self.batches: list[dict] = []        # {id, created_at, requests, done, usage}
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding='utf-8'))
            self.posts, self.batches = data.get('posts', {}), data.get('batches', [])

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps({'posts': self.posts, 'batches': self.batches}, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, self.path)           # 쓰는 도중 끊겨도 기존 파일이 깨지지 않게 교체

    def with_status(self, *statuses: str) -> list[dict]:
        return [p for p in self.posts.values() if p['status'] in statuses]

    def reset_for_reanalysis(self, channels: list[str] | None = None, statuses: tuple[str, ...] = ('saved', 'analyzed', 'failed', 'skipped', 'submitted'),
                             limit: int | None = None) -> int:
        """이미 수집한 본문은 그대로 두고 분석만 다시 하도록 글 상태를 collected 로 되돌린다(운영 DB 에는 덮어쓰기로 저장).
        channels 를 주면 그 채널만, limit 이 있으면 최신 글부터 N건만. 되돌린 글 수를 돌려준다."""
        targets = [p for p in self.posts.values() if p['status'] in statuses and (not channels or p['channel_key'] in channels)]
        targets.sort(key=lambda p: p['posted_at'], reverse=True)
        for p in targets[:limit]:
            p.update(status='collected', batch_id=None, analysis=None, error=None, overwrite=True)
        return len(targets[:limit])

    def counts(self) -> Counter:
        return Counter(p['status'] for p in self.posts.values())
