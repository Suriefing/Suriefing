/** localStorage 래퍼 — 사생활 보호 모드 등에서 예외가 나도 앱이 죽지 않게 */
const PREFIX = 'suriefing:';

export function load<T>(key: string, fallback: T): T {
	try {
		const raw = localStorage.getItem(PREFIX + key);
		return raw === null ? fallback : (JSON.parse(raw) as T);
	} catch {
		return fallback;
	}
}

export function save(key: string, value: unknown): void {
	try {
		localStorage.setItem(PREFIX + key, JSON.stringify(value));
	} catch {
		/* 저장 실패는 무시 */
	}
}

export function remove(key: string): void {
	try {
		localStorage.removeItem(PREFIX + key);
	} catch {
		/* noop */
	}
}
