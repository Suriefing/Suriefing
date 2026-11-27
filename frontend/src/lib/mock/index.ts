/*
 * 목업 API — 실제 API(src/lib/api/index.ts)와 같은 모양을 유지한다.
 * 로그인 상태·추가한 일정·팔로우는 localStorage 에 저장해 새로고침해도 남게 한다.
 */
import type {
	Cafeteria,
	Notice,
	NoticeSort,
	ScheduleEvent,
	User,
	UserProfile
} from '#lib/types.ts';
import type { ChannelId, MatchReason } from '#lib/types.ts';
import { startOfDay, toISODate } from '#lib/utils/date.ts';
import { load, remove, save } from '#lib/utils/storage.ts';
import { BUILDINGS } from '#lib/campus.ts';
import { buildAcademicEvents, buildMeals, buildNotices } from './data.ts';

const delay = <T>(value: T, ms = 220) => new Promise<T>((r) => setTimeout(() => r(value), ms));

const USER_KEY = 'mock:user';
const EVENTS_KEY = 'mock:events';

const DEMO_USER: User = {
	id: 'demo',
	nickname: '수원이',
	profile: null,
	followedBuildings: ['library']
};

function getUser(): User | null {
	return load<User | null>(USER_KEY, null);
}

function setUser(user: User): User {
	save(USER_KEY, user);
	return user;
}

const READ_KEY = 'mock:read';

/**
 * 서버가 해 줄 일을 흉내 낸다: 로그인 사용자 기준 읽음 여부 + 맞춤 이유.
 * (실제 매칭 규칙은 백엔드가 정한다 — 여기는 화면 확인용 단순 규칙)
 */
function decorate(n: Notice): Notice {
	const user = getUser();
	if (!user) return n;
	const read = load<string[]>(READ_KEY, []).includes(n.id);
	const p = user.profile;
	const matches: MatchReason[] = [];
	if (p?.dormitory && (n.channel === 'dorm' || n.targets.includes('기숙사생')))
		matches.push('dorm');
	if (p?.grade && p.grade >= 3 && n.targets.includes('3·4학년')) matches.push('grade');
	if (p?.status === 'leave' && n.targets.includes('휴학생')) matches.push('status');
	if (n.buildingId && user.followedBuildings.includes(n.buildingId)) matches.push('building');
	return { ...n, read, matches };
}

const today = () => toISODate(startOfDay());
/** 아직 안 지난 마감이 있으면 그 날짜, 없으면 정렬 맨 뒤 */
const deadlineKey = (n: Notice) => (n.deadline && n.deadline >= today() ? n.deadline : '9999');

const SORTERS: Record<NoticeSort, (a: Notice, b: Notice) => number> = {
	importance: (a, b) => b.score - a.score,
	latest: (a, b) => b.postedAt.localeCompare(a.postedAt),
	deadline: (a, b) =>
		deadlineKey(a).localeCompare(deadlineKey(b)) || b.postedAt.localeCompare(a.postedAt)
};

function userEvents(): ScheduleEvent[] {
	return load<ScheduleEvent[]>(EVENTS_KEY, []);
}

export const api = {
	getMe: () => delay(getUser()),

	login() {
		// 실제로는 백엔드 → 카카오 → 백엔드 콜백 → 프론트 redirect.
		setUser(getUser() ?? DEMO_USER);
		window.location.href = '/';
	},

	async logout(): Promise<void> {
		remove(USER_KEY);
		await delay(undefined, 100);
	},

	async updateProfile(profile: UserProfile): Promise<User> {
		const user = getUser();
		if (!user) throw new Error('로그인이 필요합니다');
		return delay(setUser({ ...user, profile }));
	},

	async setFollow(buildingId: string, follow: boolean): Promise<void> {
		const user = getUser();
		if (!user) throw new Error('로그인이 필요합니다');
		const set = new Set(user.followedBuildings);
		if (follow) set.add(buildingId);
		else set.delete(buildingId);
		setUser({ ...user, followedBuildings: [...set] });
		await delay(undefined, 80);
	},

	getNotices({
		sort = 'importance',
		channel
	}: { sort?: NoticeSort; channel?: ChannelId | null } = {}) {
		let list = buildNotices().map(decorate);
		if (channel) list = list.filter((n) => n.channel === channel);
		list.sort(SORTERS[sort]);
		return delay(list);
	},

	async getNotice(id: string): Promise<Notice> {
		const notice = buildNotices().find((n) => n.id === id);
		if (!notice) throw new Error('공지를 찾을 수 없습니다');
		return delay(decorate(notice), 120);
	},

	async markRead(id: string): Promise<void> {
		if (!getUser()) return;
		const ids = new Set(load<string[]>(READ_KEY, []));
		ids.add(id);
		save(READ_KEY, [...ids]);
		await delay(undefined, 40);
	},

	getEvents: () => delay([...buildAcademicEvents(), ...userEvents()]),

	async addEvent(event: Omit<ScheduleEvent, 'id'>): Promise<ScheduleEvent> {
		const created = { ...event, id: `e${Date.now()}` };
		save(EVENTS_KEY, [...userEvents(), created]);
		return delay(created, 80);
	},

	async removeEvent(id: string): Promise<void> {
		save(
			EVENTS_KEY,
			userEvents().filter((e) => e.id !== id)
		);
		await delay(undefined, 80);
	},

	getMeals: (date: string): Promise<Cafeteria[]> => delay(buildMeals(date)),

	getBuildings: () => delay(BUILDINGS, 100)
};
