/*
 * 목업 API — 실제 API(api/real.ts)와 같은 Api 인터페이스를 따른다.
 * 로그인 상태·담은 일정·팔로우·읽음은 localStorage 에 저장해 새로고침해도 남게 한다.
 * (PUBLIC_USE_MOCK=true 일 때만 쓰인다 — 백엔드 없이 데모·오프라인 개발용)
 */
import type { Api, NoticeQuery } from '#lib/api/types.ts';
import { BUILDINGS } from '#lib/campus.ts';
import type {
	Channel,
	Notice,
	NoticeSort,
	NoticeTarget,
	ScheduleEvent,
	User,
	UserSettings
} from '#lib/types.ts';
import { addDays, startOfDay, toISODate } from '#lib/utils/date.ts';
import { load, remove, save } from '#lib/utils/storage.ts';
import { buildAcademicEvents, buildMeals, buildNotices, type NoticeFixture } from './data.ts';

const delay = <T>(value: T, ms = 220) => new Promise<T>((r) => setTimeout(() => r(value), ms));

const USER_KEY = 'mock:user:v2';
const EVENTS_KEY = 'mock:events:v2';
const READ_KEY = 'mock:read';
const BOOKMARK_KEY = 'mock:bookmarks';
const FOLLOW_KEY = 'mock:follows';

const CHANNELS: Channel[] = [
	{ key: 'notice_main', name: '통합공지' },
	{ key: 'notice_scholarship', name: '대출·장학' },
	{ key: 'dorm', name: '기숙사' },
	{ key: 'notice_job', name: '취업지원' },
	{ key: 'library', name: '중앙도서관' },
	{ key: 'notice_grad', name: '대학원' },
	{ key: 'dsml', name: 'DS&ML센터' }
];
const CHANNEL_OF: Record<NoticeFixture['channel'], string> = {
	general: 'notice_main',
	scholarship: 'notice_scholarship',
	dorm: 'dorm',
	career: 'notice_job',
	library: 'library',
	it: 'notice_main'
};

const DEFAULT_SETTINGS: UserSettings = { notifyEnabled: false, theme: 'system', language: 'ko' };

const DEMO_USER: User = {
	id: 'demo',
	nickname: '수원이',
	profile: null,
	settings: DEFAULT_SETTINGS
};

const getUser = () => load<User | null>(USER_KEY, null);
const setUser = (user: User) => (save(USER_KEY, user), user);

/** 목업의 백엔드 건물 id — campus.ts 순서대로 1부터 */
const mockApiId = (frontId: string) => BUILDINGS.findIndex((b) => b.id === frontId) + 1;

interface StoredEvent {
	id: string;
	title: string;
	date: string;
	postId: string;
}
const userEvents = () => load<StoredEvent[]>(EVENTS_KEY, []);
const follows = () => load<string[]>(FOLLOW_KEY, []);

function toTarget(targets: string[]): NoticeTarget {
	return {
		affiliations: [],
		grades: targets.includes('3·4학년') ? [3, 4] : [],
		statuses: [],
		majors: [],
		dormOnly: targets.includes('기숙사생'),
		internationalOnly: false,
		shuttleOnly: false
	};
}

/** 서버가 해 줄 일을 흉내 낸다: 읽음·맞춤·담은 일정 여부 */
function toNotice(f: NoticeFixture, detail = false): Notice {
	const user = getUser();
	const p = user?.profile;
	const target = toTarget(f.targets);
	const matchesMe =
		!!user &&
		((!!p?.dormitory && target.dormOnly) ||
			(!!p?.grade && p.grade >= 3 && target.grades.includes(p.grade)) ||
			(!!f.buildingId && follows().includes(f.buildingId)));
	const importance = f.importance === 'high' ? (f.score >= 90 ? 'urgent' : 'required') : 'normal';
	return {
		id: f.id,
		channel: CHANNELS.find((c) => c.key === CHANNEL_OF[f.channel])!,
		title: f.title,
		summary: f.summary,
		category: null,
		importance,
		postedAt: f.postedAt,
		deadline: f.deadline,
		url: f.url,
		isNew: Date.now() - new Date(f.postedAt).getTime() < 86_400_000,
		isPinned: false,
		hasAttachment: false,
		buildings: f.buildingId
			? [{ id: mockApiId(f.buildingId), name: BUILDINGS.find((b) => b.id === f.buildingId)!.name }]
			: [],
		matchesMe,
		saved: userEvents().some((e) => e.postId === f.id),
		savedEventId: userEvents().find((e) => e.postId === f.id)?.id,
		read: user ? load<string[]>(READ_KEY, []).includes(f.id) : undefined,
		bookmarked: user ? load<string[]>(BOOKMARK_KEY, []).includes(f.id) : undefined,
		...(detail ? { content: f.points.map((x) => `• ${x}`).join('\n'), author: null, target } : {})
	};
}

const today = () => toISODate(startOfDay());
const deadlineKey = (n: Notice) => (n.deadline && n.deadline >= today() ? n.deadline : '9999');

const SORTERS: Record<NoticeSort, (a: Notice, b: Notice) => number> = {
	importance: (a, b) => b.postedAt.localeCompare(a.postedAt),
	latest: (a, b) => b.postedAt.localeCompare(a.postedAt),
	deadline: (a, b) =>
		deadlineKey(a).localeCompare(deadlineKey(b)) || b.postedAt.localeCompare(a.postedAt)
};
const IMPORTANCE_RANK = { urgent: 0, required: 1, recommended: 2, normal: 3 };

/** 읽지 않은 공지: 최근 7일 안에 올라온 글 중 안 연 것 (백엔드 UNREAD_DAYS 와 같게) */
const isUnread = (n: Notice) =>
	n.read === false && n.postedAt >= addDays(startOfDay(), -7).toISOString();

function allEvents(): ScheduleEvent[] {
	return [
		...buildAcademicEvents(),
		...userEvents().map<ScheduleEvent>((e) => ({
			id: e.id,
			kind: 'mine',
			title: e.title,
			date: e.date,
			postId: e.postId
		}))
	];
}

function requireUser(): User {
	const user = getUser();
	if (!user) throw new Error('로그인이 필요합니다');
	return user;
}

export const mockApi: Api = {
	getMe: () => delay(getUser()),

	login() {
		// 실제로는 백엔드 → 카카오 → 백엔드 콜백 → 프론트 redirect
		setUser(getUser() ?? DEMO_USER);
		window.location.href = '/';
	},

	async devLogin() {
		setUser(getUser() ?? DEMO_USER);
	},

	async logout() {
		remove(USER_KEY);
		await delay(undefined, 100);
	},

	async updateProfile(profile) {
		return delay(setUser({ ...requireUser(), profile }));
	},

	async updateSettings(settings) {
		const user = requireUser();
		return delay(setUser({ ...user, settings: { ...user.settings, ...settings } }), 80);
	},

	async startWithdraw() {
		[USER_KEY, EVENTS_KEY, READ_KEY, FOLLOW_KEY, BOOKMARK_KEY].forEach(remove);
		return delay(null, 100);
	},

	async getHome() {
		const notices = buildNotices().map((f) => toNotice(f));
		const soon = notices
			.filter(
				(n) =>
					n.deadline && n.deadline >= today() && n.deadline <= toISODate(addDays(startOfDay(), 7))
			)
			.sort((a, b) => a.deadline!.localeCompare(b.deadline!));
		const top = soon[0];
		return delay({
			newCount: notices.filter((n) => n.isNew).length,
			// 실서버와 같이 읽지 않은 '맞춤' 공지만 센다
			unreadCount: getUser() ? notices.filter((n) => isUnread(n) && n.matchesMe).length : null,
			deadlineWeekCount: soon.length,
			topDeadline: top
				? {
						postId: top.id,
						title: top.title,
						dDay: Math.round(
							(new Date(top.deadline!).getTime() - startOfDay().getTime()) / 86_400_000
						)
					}
				: null,
			todayMeals: buildMeals(today())
		});
	},

	getChannels: () => delay(CHANNELS, 80),

	async getNotices({
		sort = 'importance',
		channel,
		buildingId,
		q,
		unread,
		important,
		forMe,
		bookmarked,
		affiliations = [],
		grades = [],
		page = 1,
		size = 20
	}: NoticeQuery = {}) {
		let list = buildNotices().map((f) => toNotice(f));
		if (important)
			list = list.filter((n) => n.importance === 'urgent' || n.importance === 'required');
		if (forMe) list = list.filter((n) => n.matchesMe);
		if (bookmarked) list = list.filter((n) => n.bookmarked);
		// 대상자: 대상 제한이 없거나, 고른 학년에 해당하는 공지 (목업 대상은 학년만 있다)
		if (affiliations.length || grades.length)
			list = list.filter(
				(n) =>
					!n.target?.grades.length ||
					!grades.length ||
					n.target.grades.some((g) => grades.includes(g))
			);
		const word = q?.trim().toLowerCase();
		if (word)
			list = list.filter((n) =>
				[n.title, n.summary ?? ''].some((s) => s.toLowerCase().includes(word))
			);
		if (unread) list = list.filter(isUnread);
		if (channel) list = list.filter((n) => n.channel.key === channel);
		if (buildingId !== undefined)
			list = list.filter((n) => n.buildings.some((b) => b.id === buildingId));
		list.sort(
			sort === 'importance'
				? (a, b) =>
						IMPORTANCE_RANK[a.importance] - IMPORTANCE_RANK[b.importance] ||
						b.postedAt.localeCompare(a.postedAt)
				: SORTERS[sort]
		);
		return delay({
			items: list.slice((page - 1) * size, page * size),
			total: list.length,
			page,
			size
		});
	},

	async getNotice(id) {
		const f = buildNotices().find((n) => n.id === id);
		if (!f) throw new Error('공지를 찾을 수 없습니다');
		return delay(toNotice(f, true), 120);
	},

	async setBookmark(id, on) {
		requireUser();
		const ids = new Set(load<string[]>(BOOKMARK_KEY, []));
		if (on) ids.add(id);
		else ids.delete(id);
		save(BOOKMARK_KEY, [...ids]);
		await delay(undefined, 60);
	},

	async markRead(id) {
		if (!getUser()) return;
		const ids = new Set(load<string[]>(READ_KEY, []));
		ids.add(id);
		save(READ_KEY, [...ids]);
		await delay(undefined, 40);
	},

	async getMonthEvents(year, month) {
		const first = toISODate(new Date(year, month - 1, 1));
		const last = toISODate(new Date(year, month, 0));
		return delay(allEvents().filter((e) => e.date <= last && (e.endDate ?? e.date) >= first));
	},

	async getUpcoming(limit = 8) {
		return delay(
			allEvents()
				.filter((e) => (e.endDate ?? e.date) >= today())
				.sort((a, b) => a.date.localeCompare(b.date))
				.slice(0, limit)
		);
	},

	async saveNotice(postId) {
		requireUser();
		const f = buildNotices().find((n) => n.id === postId);
		if (!f) throw new Error('공지를 찾을 수 없습니다');
		let stored = userEvents().find((e) => e.postId === postId);
		if (!stored) {
			stored = {
				id: `e${Date.now()}`,
				title: f.title,
				date: f.deadline ?? toISODate(new Date(f.postedAt)),
				postId
			};
			save(EVENTS_KEY, [...userEvents(), stored]);
		}
		return delay<ScheduleEvent>(
			{ id: stored.id, kind: 'mine', title: stored.title, date: stored.date, postId },
			80
		);
	},

	// 목업 공지에는 활동이 없다
	async saveActivity() {
		throw new Error('목업에는 활동 일정이 없습니다');
	},

	async removeEvent(id) {
		save(
			EVENTS_KEY,
			userEvents().filter((e) => e.id !== id)
		);
		await delay(undefined, 80);
	},

	async getMealWeek(date) {
		const d = new Date(`${date}T00:00:00`);
		const monday = addDays(d, -((d.getDay() + 6) % 7));
		return delay(
			Array.from({ length: 7 }, (_, i) => {
				const day = toISODate(addDays(monday, i));
				return { date: day, cafeterias: buildMeals(day) };
			})
		);
	},

	// 목업에는 건물 소식이 없다
	getCampusAlerts: () => delay([], 80),

	async getBuildings() {
		const followed = follows();
		const counts = new Map<string, number>();
		for (const f of buildNotices()) {
			if (f.buildingId) counts.set(f.buildingId, (counts.get(f.buildingId) ?? 0) + 1);
		}
		return delay(
			BUILDINGS.map((b) => ({
				...b,
				apiId: mockApiId(b.id),
				noticeCount: counts.get(b.id) ?? 0,
				followed: followed.includes(b.id)
			})),
			100
		);
	},

	async setFollow(building, follow) {
		requireUser();
		const set = new Set(follows());
		if (follow) set.add(building.id);
		else set.delete(building.id);
		save(FOLLOW_KEY, [...set]);
		await delay(undefined, 80);
	},

	async getVapidKey(): Promise<string> {
		throw new Error('목업에서는 푸시를 쓸 수 없습니다');
	},
	async subscribePush() {},
	async unsubscribePush() {}
};
