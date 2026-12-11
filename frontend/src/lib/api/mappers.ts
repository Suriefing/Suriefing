/*
 * 백엔드 응답(snake_case, 숫자 id) → 화면 모델(camelCase, 문자열 id) 변환.
 * 응답 모양은 backend 의 /openapi.json 기준이다.
 */
import type { ApiBuildingInfo } from '#lib/building-map.ts';
import type {
	Affiliation,
	Cafeteria,
	Channel,
	EnrollmentStatus,
	HomeData,
	Importance,
	Language,
	Meal,
	MealDay,
	MealTime,
	Notice,
	NoticePage,
	NoticeTarget,
	ScheduleEvent,
	Theme,
	User,
	UserProfile,
	UserSettings
} from '#lib/types.ts';

/* ── 백엔드 원본 형태 (필요한 필드만) ─────────────── */

export interface RawChannel {
	key: string;
	name: string;
}
export interface RawTarget {
	affiliations?: string[];
	grades?: number[];
	majors?: string[];
	dorm_only?: boolean;
	international_only?: boolean;
}
export interface RawPost {
	id: number;
	channel: RawChannel;
	title: string;
	summary: string | null;
	category: string | null;
	importance: string;
	posted_at: string;
	deadline: string | null;
	url: string;
	is_new: boolean;
	is_pinned: boolean;
	has_attachment: boolean;
	buildings: { id: number; name: string }[];
	matches_me?: boolean | null;
	saved?: boolean | null;
	saved_event_id?: number | null;
	is_read?: boolean | null;
	content?: string;
	author?: string | null;
	target?: RawTarget;
}
export interface RawPostList {
	items: RawPost[];
	total: number;
	page: number;
	size: number;
}
export interface RawEvent {
	id: number;
	kind: string;
	title: string;
	start_date: string;
	end_date: string | null;
	post_id?: number | null;
	memo?: string | null;
}
export interface RawMeal {
	meal_type: string;
	corner: string;
	menu: string[];
	start_time: string | null;
	end_time: string | null;
	price: number | null;
}
export interface RawCafeteria {
	key: string;
	name: string;
	location: string | null;
	meals: RawMeal[];
}
export interface RawHome {
	new_count: number;
	unread_count: number | null;
	deadline_week_count: number;
	top_deadline: { post_id: number; title: string; d_day: number } | null;
	today_meals: RawCafeteria[];
}
export interface RawBuilding {
	id: number;
	name: string;
	notice_count: number;
	followed?: boolean | null;
}
export interface RawUser {
	id: number;
	nickname: string;
	profile_image: string | null;
	profile: {
		affiliation?: string;
		major?: string | null;
		enrollment_status?: string;
		grade?: number | null;
		dorm_resident?: boolean;
		international_student?: boolean;
	};
	settings: { notify_enabled: boolean; theme: string; language: string };
	profile_completed: boolean;
}

/* ── 변환 ─────────────────────────────────── */

export const toChannel = (c: RawChannel): Channel => ({ key: c.key, name: c.name });

const IMPORTANCE: Importance[] = ['urgent', 'required', 'recommended', 'normal'];

function toTarget(t: RawTarget | undefined): NoticeTarget | undefined {
	if (!t) return undefined;
	return {
		affiliations: t.affiliations ?? [],
		grades: t.grades ?? [],
		majors: t.majors ?? [],
		dormOnly: t.dorm_only ?? false,
		internationalOnly: t.international_only ?? false
	};
}

export function toNotice(p: RawPost): Notice {
	return {
		id: String(p.id),
		channel: toChannel(p.channel),
		title: p.title,
		summary: p.summary,
		category: p.category,
		importance: IMPORTANCE.includes(p.importance as Importance)
			? (p.importance as Importance)
			: 'normal',
		postedAt: p.posted_at,
		deadline: p.deadline ?? undefined,
		url: p.url,
		isNew: p.is_new,
		isPinned: p.is_pinned,
		hasAttachment: p.has_attachment,
		buildings: p.buildings,
		matchesMe: !!p.matches_me,
		saved: !!p.saved,
		savedEventId: p.saved_event_id != null ? String(p.saved_event_id) : undefined,
		read: p.is_read ?? undefined,
		content: p.content,
		author: p.author,
		target: toTarget(p.target)
	};
}

export const toNoticePage = (r: RawPostList): NoticePage => ({
	items: r.items.map(toNotice),
	total: r.total,
	page: r.page,
	size: r.size
});

export function toEvent(e: RawEvent): ScheduleEvent {
	return {
		id: String(e.id),
		kind: e.kind === 'academic' ? 'academic' : 'mine',
		title: e.title,
		date: e.start_date,
		endDate: e.end_date ?? undefined,
		postId: e.post_id != null ? String(e.post_id) : undefined,
		memo: e.memo ?? undefined
	};
}

const MEAL_TIMES: MealTime[] = ['breakfast', 'lunch', 'dinner'];

function toMeal(m: RawMeal): Meal {
	return {
		time: MEAL_TIMES.includes(m.meal_type as MealTime) ? (m.meal_type as MealTime) : 'lunch',
		corner: m.corner,
		items: m.menu,
		price: m.price,
		hours: m.start_time && m.end_time ? `${m.start_time}–${m.end_time}` : undefined
	};
}

export const toCafeteria = (c: RawCafeteria): Cafeteria => ({
	id: c.key,
	name: c.name,
	location: c.location,
	meals: c.meals.map(toMeal)
});

export const toMealDays = (days: { date: string; cafeterias: RawCafeteria[] }[]): MealDay[] =>
	days.map((d) => ({ date: d.date, cafeterias: d.cafeterias.map(toCafeteria) }));

export const toHome = (h: RawHome): HomeData => ({
	newCount: h.new_count,
	unreadCount: h.unread_count,
	deadlineWeekCount: h.deadline_week_count,
	topDeadline: h.top_deadline
		? {
				postId: String(h.top_deadline.post_id),
				title: h.top_deadline.title,
				dDay: h.top_deadline.d_day
			}
		: null,
	todayMeals: h.today_meals.map(toCafeteria)
});

export const toBuildingInfo = (b: RawBuilding): ApiBuildingInfo => ({
	id: b.id,
	name: b.name,
	noticeCount: b.notice_count,
	followed: !!b.followed
});

export function toUser(u: RawUser): User {
	const p = u.profile;
	const profile: UserProfile | null = u.profile_completed
		? {
				affiliation: (p.affiliation as Affiliation) ?? 'undergrad',
				major: p.major ?? '',
				status: (p.enrollment_status as EnrollmentStatus) ?? 'enrolled',
				grade: p.grade ?? null,
				dormitory: !!p.dorm_resident,
				isInternational: !!p.international_student
			}
		: null;
	const settings: UserSettings = {
		notifyEnabled: u.settings.notify_enabled,
		theme: u.settings.theme as Theme,
		language: u.settings.language as Language
	};
	return {
		id: String(u.id),
		nickname: u.nickname,
		// 카카오 CDN 은 https 도 된다 — http 이미지는 https 페이지에서 막힌다
		profileImage: u.profile_image?.replace(/^http:\/\//, 'https://') ?? undefined,
		profile,
		settings
	};
}

/** 화면 프로필 → 백엔드 ProfileIn */
export const fromProfile = (p: UserProfile) => ({
	affiliation: p.affiliation,
	major: p.major,
	enrollment_status: p.status,
	grade: p.grade,
	dorm_resident: p.dormitory,
	international_student: p.isInternational
});
