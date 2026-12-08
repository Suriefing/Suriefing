/*
 * 로그인 토큰 저장소.
 * 백엔드는 카카오 로그인 후 CLIENT_URL/auth/callback#token=JWT 로 돌려보낸다.
 * 프론트는 이 토큰을 localStorage 에 두고 모든 요청에 `Authorization: Bearer` 로 보낸다.
 * (백엔드에 토큰 갱신 API가 없다 — 만료(기본 30일)되면 다시 로그인한다)
 */
import { load, remove, save } from '#lib/utils/storage.ts';

const KEY = 'token';

export const getToken = (): string | null => load<string | null>(KEY, null);
export const setToken = (token: string) => save(KEY, token);
export const clearToken = () => remove(KEY);
