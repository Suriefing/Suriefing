/*
 * 실제 백엔드 API (backend/docs/03_API명세.md).
 * 요청은 Authorization: Bearer 토큰으로 하고, 응답은 mappers.ts 로 화면 모델로 바꾼다.
 */
import { mergeBuildings } from '#lib/building-map.ts';
import type { Api } from './types.ts';
import { clearToken, getToken, setToken } from './auth.ts';
import { API_BASE, ApiError, request } from './client.ts';
import {
	fromProfile,
	toAlert,
	toBuildingInfo,
	toChannel,
	toEvent,
	toHome,
	toMealDays,
	toNotice,
	toNoticePage,
	toUser,
	type RawAlert,
	type RawBuilding,
	type RawChannel,
	type RawEvent,
	type RawHome,
	type RawPost,
	type RawPostList,
	type RawUser
} from './mappers.ts';

const json = (body: unknown) => JSON.stringify(body);

export const realApi: Api = {
	async getMe() {
		if (!getToken()) return null;
		try {
			return toUser(await request<RawUser>('/users/me'));
		} catch (e) {
			if (e instanceof ApiError && e.status === 401) return null;
			throw e;
		}
	},

	login() {
		window.location.href = `${API_BASE}/auth/kakao/login`;
	},

	async devLogin(nickname) {
		const r = await request<{ access_token: string }>(
			`/auth/dev-login?nickname=${encodeURIComponent(nickname)}`,
			{ method: 'POST' }
		);
		setToken(r.access_token);
	},

	// 서버에 로그아웃 API가 없다 (JWT) — 토큰만 지운다
	async logout() {
		clearToken();
	},

	async updateProfile(profile) {
		return toUser(
			await request<RawUser>('/users/me/profile', {
				method: 'PUT',
				body: json(fromProfile(profile))
			})
		);
	},

	async updateSettings(settings) {
		return toUser(
			await request<RawUser>('/users/me/settings', {
				method: 'PATCH',
				body: json({
					notify_enabled: settings.notifyEnabled,
					theme: settings.theme,
					language: settings.language
				})
			})
		);
	},

	async startWithdraw() {
		const r = await request<{ redirect_url: string | null }>('/auth/kakao/withdraw', {
			method: 'POST'
		});
		if (r.redirect_url === null) clearToken();
		return r.redirect_url;
	},

	async getHome() {
		return toHome(await request<RawHome>('/home'));
	},

	async getChannels() {
		return (await request<RawChannel[]>('/channels')).map(toChannel);
	},

	async getNotices({
		sort = 'importance',
		channel,
		buildingId,
		q: search,
		unread,
		important,
		forMe,
		bookmarked,
		affiliations = [],
		grades = [],
		page = 1,
		size = 20
	} = {}) {
		const q = new URLSearchParams({ sort, page: String(page), size: String(size) });
		if (bookmarked) q.set('bookmarked', 'true');
		// 대상자 필터는 쿼리를 반복해서 붙인다 (?affiliation=staff&affiliation=grad&grade=1)
		for (const a of affiliations) q.append('affiliation', a);
		for (const g of grades) q.append('grade', String(g));
		if (important) q.set('important', 'true');
		if (forMe) q.set('for_me', 'true');
		if (search?.trim()) q.set('q', search.trim().slice(0, 100));
		if (unread) q.set('unread', 'true');
		if (channel) q.set('channel', channel);
		if (buildingId !== undefined) q.set('building_id', String(buildingId));
		return toNoticePage(await request<RawPostList>(`/posts?${q}`));
	},

	async getNotice(id) {
		return toNotice(await request<RawPost>(`/posts/${id}`));
	},

	async setBookmark(id, on) {
		await request<void>(`/posts/${id}/bookmark`, { method: on ? 'PUT' : 'DELETE' });
	},

	async markRead(id) {
		await request<void>(`/posts/${id}/read`, { method: 'PUT' });
	},

	async getMonthEvents(year, month) {
		const r = await request<{ events: RawEvent[] }>(`/schedule/month?year=${year}&month=${month}`);
		return r.events.map(toEvent);
	},

	async getUpcoming(limit = 8) {
		return (await request<RawEvent[]>(`/schedule/upcoming?limit=${limit}`)).map(toEvent);
	},

	async saveNotice(postId) {
		return toEvent(
			await request<RawEvent>('/me/events', {
				method: 'POST',
				body: json({ post_id: Number(postId) })
			})
		);
	},

	async saveActivity(activityId, sessionIds) {
		return toEvent(
			await request<RawEvent>('/me/events', {
				method: 'POST',
				body: json({
					activity_id: Number(activityId),
					...(sessionIds?.length ? { session_ids: sessionIds.map(Number) } : {})
				})
			})
		);
	},

	async removeEvent(id) {
		await request<void>(`/me/events/${id}`, { method: 'DELETE' });
	},

	async getMealWeek(date) {
		const r = await request<{
			days: { date: string; cafeterias: Parameters<typeof toMealDays>[0][number]['cafeterias'] }[];
		}>(`/cafeteria/week?date=${date}`);
		return toMealDays(r.days);
	},

	async getCampusAlerts() {
		return (await request<RawAlert[]>('/campus/alerts')).map(toAlert);
	},

	async getBuildings() {
		return mergeBuildings((await request<RawBuilding[]>('/buildings')).map(toBuildingInfo));
	},

	async setFollow(building, follow) {
		if (building.apiId === undefined) throw new Error(`백엔드에 없는 건물: ${building.name}`);
		await request<void>(`/buildings/${building.apiId}/follow`, {
			method: follow ? 'PUT' : 'DELETE'
		});
	},

	async getVapidKey() {
		return (await request<{ public_key: string }>('/push/vapid-key')).public_key;
	},

	async subscribePush(subscription) {
		await request<void>('/push/subscriptions', { method: 'POST', body: json(subscription) });
	},

	async unsubscribePush(endpoint) {
		await request<void>(`/push/subscriptions?endpoint=${encodeURIComponent(endpoint)}`, {
			method: 'DELETE'
		});
	}
};
