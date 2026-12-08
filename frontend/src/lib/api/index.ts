/*
 * 화면에서 쓰는 API 진입점.
 * PUBLIC_USE_MOCK=true 면 목업(src/lib/mock), 아니면 실제 백엔드(real.ts).
 */
import { PUBLIC_USE_MOCK } from '$app/env/public';
import { mockApi } from '#lib/mock/index.ts';
import type { Api } from './types.ts';
import { realApi } from './real.ts';

export { ApiError } from './client.ts';
export type { Api, NoticeQuery } from './types.ts';

export const api: Api = PUBLIC_USE_MOCK ? mockApi : realApi;
