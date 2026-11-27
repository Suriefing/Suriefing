"""docs/03_API명세.md 의 엔드포인트 표를 라우터에서 자동 생성한다: uv run python -m suriefing.api.tools.gen_api_doc
머리말/요청·응답 메모는 같은 폴더의 api_doc_head.md / api_doc_memo.md 를 고쳐서 관리한다."""
from pathlib import Path

from fastapi.routing import APIRoute

from suriefing.api.main import ROUTERS
from suriefing.shared.config import ROOT_DIR

HERE = Path(__file__).parent
ORDER = ['health', 'auth', 'home', 'posts', 'channels', 'schedule', 'my-events', 'cafeteria', 'buildings', 'users', 'push', 'internal']


def _auth(route: APIRoute, router_deps: list) -> str:
    names: set[str] = set()

    def walk(dep) -> None:
        for sub in dep.dependencies:
            names.add(getattr(sub.call, '__name__', ''))
            walk(sub)
    walk(route.dependant)
    names |= {getattr(d.dependency, '__name__', '') for d in router_deps}
    if 'require_internal_key' in names:
        return '🔑 내부 키'
    if 'get_current_user' in names:
        return '🔒 로그인'
    if 'get_optional_user' in names:
        return '🔓 선택(로그인 시 개인화)'
    return '공개'


def main() -> None:
    rows = []
    for module in ROUTERS:
        router = module.router
        for r in router.routes:
            if isinstance(r, APIRoute):
                for method in sorted(r.methods - {'HEAD'}):
                    rows.append((router.tags[0], method, r.path, _auth(r, router.dependencies), r.summary or r.name))
    rows.sort(key=lambda x: ORDER.index(x[0]) if x[0] in ORDER else 99)
    table = ['| 분류 | 메서드 | 경로 | 인증 | 설명 |', '|---|---|---|---|---|']
    table += [f'| {t} | `{m}` | `{p}` | {a} | {s} |' for t, m, p, a, s in rows]
    (ROOT_DIR / 'docs' / '03_API명세.md').write_text(
        (HERE / 'api_doc_head.md').read_text() + '\n'.join(table) + '\n\n' + (HERE / 'api_doc_memo.md').read_text(), encoding='utf-8')
    print(f'{len(rows)}개 엔드포인트 → docs/03_API명세.md')


if __name__ == '__main__':
    main()
