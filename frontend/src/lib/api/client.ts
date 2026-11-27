import { PUBLIC_API_BASE_URL } from '$app/env/public';

export class ApiError extends Error {
	constructor(
		public status: number,
		message: string
	) {
		super(message);
	}
}

export const API_BASE = PUBLIC_API_BASE_URL;

let refreshing: Promise<boolean> | null = null;

/** 액세스 토큰 갱신. 동시에 여러 요청이 401을 받아도 refresh 는 한 번만 보낸다. */
function refresh(): Promise<boolean> {
	refreshing ??= fetch(`${API_BASE}/auth/refresh`, { method: 'POST', credentials: 'include' })
		.then((r) => r.ok)
		.catch(() => false)
		.finally(() => {
			refreshing = null;
		});
	return refreshing;
}

/**
 * 공통 API 요청. 토큰은 HttpOnly 쿠키라 프론트는 다루지 않는다.
 * 401 → /auth/refresh → 원 요청 1회 재시도.
 */
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
	const doFetch = () =>
		fetch(`${API_BASE}${path}`, {
			...init,
			credentials: 'include',
			headers: {
				Accept: 'application/json',
				...(init.body ? { 'Content-Type': 'application/json' } : {}),
				...init.headers
			}
		});

	let res = await doFetch();
	if (res.status === 401 && (await refresh())) {
		res = await doFetch();
	}
	if (!res.ok) {
		throw new ApiError(res.status, `${init.method ?? 'GET'} ${path} → ${res.status}`);
	}
	if (res.status === 204) return undefined as T;
	return res.json() as Promise<T>;
}
