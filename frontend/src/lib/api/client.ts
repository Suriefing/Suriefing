import { PUBLIC_API_BASE_URL } from '$app/env/public';
import { loading } from '#lib/stores/loading.svelte.ts';
import { clearToken, getToken } from './auth.ts';

export class ApiError extends Error {
	constructor(
		public status: number,
		message: string
	) {
		super(message);
	}
}

export const API_BASE = PUBLIC_API_BASE_URL;

/** 401 을 받으면(토큰 만료·무효) 토큰을 지우고 이 콜백을 부른다 — 세션 상태를 비로그인으로 돌린다 */
let onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: () => void) => (onUnauthorized = fn);

/**
 * 공통 API 요청. 응답이 JSON 이면 파싱해서 돌려준다 (204 는 undefined).
 * 오류 본문은 {"detail": "메시지"} 형태. 진행 중인 요청은 화면 맨 위 로딩 표시줄에 반영된다.
 */
export function request<T>(path: string, init: RequestInit = {}): Promise<T> {
	return loading.track(send<T>(path, init));
}

async function send<T>(path: string, init: RequestInit): Promise<T> {
	const token = getToken();
	const res = await fetch(`${API_BASE}${path}`, {
		...init,
		headers: {
			Accept: 'application/json',
			...(init.body ? { 'Content-Type': 'application/json' } : {}),
			...(token ? { Authorization: `Bearer ${token}` } : {}),
			...init.headers
		}
	});

	if (res.status === 401 && token) {
		clearToken();
		onUnauthorized?.();
	}
	if (!res.ok) {
		let detail = '';
		try {
			const body = await res.json();
			detail = typeof body?.detail === 'string' ? body.detail : '';
		} catch {
			/* 본문 없음 */
		}
		throw new ApiError(res.status, detail || `${init.method ?? 'GET'} ${path} → ${res.status}`);
	}
	if (res.status === 204) return undefined as T;
	return res.json() as Promise<T>;
}
