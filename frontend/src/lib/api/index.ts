/*
 * 화면에서 쓰는 API 함수 모음.
 * PUBLIC_USE_MOCK=true 면 목업으로, 아니면 백엔드로 요청한다.
 * ⚠️ 엔드포인트 경로·응답 형태는 백엔드와 합의 전 임시안 (CLAUDE.md 8·9절).
 */
import { PUBLIC_USE_MOCK } from '$app/env/public';
import type {
	Building,
	Cafeteria,
	ChannelId,
	Notice,
	NoticeSort,
	ScheduleEvent,
	User,
	UserProfile
} from '#lib/types.ts';
import { API_BASE, ApiError, request } from './client.ts';
import * as mock from '#lib/mock/index.ts';
import { BUILDINGS } from '#lib/campus.ts';

export { ApiError };

const json = (body: unknown) => JSON.stringify(body);

export interface NoticeQuery {
	sort?: NoticeSort;
	channel?: ChannelId | null;
}

export const api = PUBLIC_USE_MOCK
	? mock.api
	: {
			/** 로그인 안 돼 있으면 null */
			async getMe(): Promise<User | null> {
				try {
					return await request<User>('/api/me');
				} catch (e) {
					if (e instanceof ApiError && e.status === 401) return null;
					throw e;
				}
			},
			login() {
				window.location.href = `${API_BASE}/auth/login`;
			},
			logout: () => request<void>('/auth/logout', { method: 'POST' }),
			updateProfile: (profile: UserProfile) =>
				request<User>('/api/me/profile', { method: 'PUT', body: json(profile) }),
			setFollow: (buildingId: string, follow: boolean) =>
				request<void>(`/api/me/follows/${buildingId}`, { method: follow ? 'PUT' : 'DELETE' }),

			getNotices({ sort = 'importance', channel }: NoticeQuery = {}) {
				const q = new URLSearchParams({ sort });
				if (channel) q.set('channel', channel);
				return request<Notice[]>(`/api/notices?${q}`);
			},
			getNotice: (id: string) => request<Notice>(`/api/notices/${id}`),
			/** 읽음 처리 — 로그인 사용자만. 실패해도 화면은 진행 */
			markRead: (id: string) => request<void>(`/api/notices/${id}/read`, { method: 'PUT' }),

			getEvents: () => request<ScheduleEvent[]>('/api/events'),
			addEvent: (event: Omit<ScheduleEvent, 'id'>) =>
				request<ScheduleEvent>('/api/events', { method: 'POST', body: json(event) }),
			removeEvent: (id: string) => request<void>(`/api/events/${id}`, { method: 'DELETE' }),

			getMeals: (date: string) => request<Cafeteria[]>(`/api/meals?date=${date}`),
			// 건물 목록은 프론트 정적 데이터(src/lib/campus.ts) — 백엔드는 id 만 공유
			getBuildings: async (): Promise<Building[]> => BUILDINGS
		};

export type Api = typeof mock.api;
