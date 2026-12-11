/*
 * 로그인 후 돌아갈 페이지.
 * 카카오 로그인은 다른 사이트를 거쳐 /auth/callback 으로 돌아오므로, 떠나기 전 주소를 sessionStorage(같은 탭)에 적어 둔다.
 *  - /login 으로 들어올 때: 직전 페이지 (login 페이지의 afterNavigate)
 *  - 카카오 버튼을 누를 때: /login 이 아닌 곳(마이 등)에서 눌렀다면 지금 페이지
 */
const KEY = 'suriefing:return-to';

/** 로그인 흐름 자체의 페이지는 돌아갈 곳이 아니다 */
const SKIP = ['/login', '/auth/callback'];

/** 같은 사이트 안의 경로만 받는다 (//evil.com 같은 주소 차단) */
function safe(path: string | null): string | null {
	if (!path || !path.startsWith('/') || path.startsWith('//')) return null;
	if (SKIP.some((p) => path === p || path.startsWith(p + '?') || path.startsWith(p + '/')))
		return null;
	return path;
}

export function rememberReturn(url: URL | string): void {
	const path = safe(typeof url === 'string' ? url : url.pathname + url.search);
	if (!path) return;
	try {
		sessionStorage.setItem(KEY, path);
	} catch {
		/* 저장 못 하면 홈으로 간다 */
	}
}

/** 적어 둔 경로를 꺼내고 지운다 (없으면 null) */
export function takeReturn(): string | null {
	try {
		const path = sessionStorage.getItem(KEY);
		sessionStorage.removeItem(KEY);
		return safe(path);
	} catch {
		return null;
	}
}
