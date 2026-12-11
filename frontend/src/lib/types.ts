/*
 * 도메인 타입 — 백엔드 API(backend/docs/03_API명세.md, /openapi.json)에 맞춘 화면용 모델.
 * 백엔드 응답(snake_case, 숫자 id)은 api/mappers.ts 에서 이 모양(camelCase, 문자열 id)으로 바꾼다.
 */

/** 공지 채널 — 백엔드 /channels (key 는 notice_main, dorm 등) */
export interface Channel {
	key: string;
	name: string;
}

/** urgent 긴급 / required 필수 / recommended 권장 / normal 일반 */
export type Importance = 'urgent' | 'required' | 'recommended' | 'normal';

/** 공지 대상 — 모두 비어 있으면(그리고 두 플래그가 false 면) 전체 대상 */
export interface NoticeTarget {
	affiliations: string[];
	grades: number[];
	majors: string[];
	dormOnly: boolean;
	internationalOnly: boolean;
}

export interface BuildingRef {
	/** 백엔드 건물 id */
	id: number;
	name: string;
}

export interface Notice {
	id: string;
	channel: Channel;
	title: string;
	/** AI 한 줄 요약 */
	summary: string | null;
	category: string | null;
	importance: Importance;
	postedAt: string; // ISO
	/** 신청 마감 등 핵심 날짜 (YYYY-MM-DD) */
	deadline?: string;
	/** 학교 홈페이지 원문 링크 */
	url: string;
	isNew: boolean;
	isPinned: boolean;
	hasAttachment: boolean;
	buildings: BuildingRef[];
	/** 내 설정과 맞는 공지인지 (로그인 사용자만 의미 있음) */
	matchesMe: boolean;
	/** 내 일정에 담았는지 */
	saved: boolean;
	/** 담았다면 그 일정 id — 취소할 때 바로 쓴다 */
	savedEventId?: string;
	/** 읽음 여부(로그인 시). 읽은 공지는 목록에서 제목을 흐리게 표시한다 */
	read?: boolean;
	/* 상세에서만 */
	content?: string;
	author?: string | null;
	target?: NoticeTarget;
}

export interface NoticePage {
	items: Notice[];
	total: number;
	page: number;
	size: number;
}

/** importance: 중요도순 / latest: 최신순 / deadline: 마감 임박순 */
export type NoticeSort = 'importance' | 'latest' | 'deadline';

/** mine 내가 담은 일정 / academic 학사일정 */
export type EventKind = 'mine' | 'academic';

export interface ScheduleEvent {
	id: string;
	kind: EventKind;
	title: string;
	date: string; // YYYY-MM-DD
	endDate?: string; // YYYY-MM-DD (기간 일정)
	postId?: string;
	memo?: string;
}

export type MealTime = 'breakfast' | 'lunch' | 'dinner';

/** 한 끼의 한 코너 (식당·끼니당 코너가 여러 개일 수 있다) */
export interface Meal {
	time: MealTime;
	corner: string;
	items: string[];
	price: number | null;
	hours?: string;
}

export interface Cafeteria {
	id: string;
	name: string;
	location: string | null;
	meals: Meal[];
}

export interface MealDay {
	date: string; // YYYY-MM-DD
	cafeterias: Cafeteria[];
}

export type BuildingCategory = 'academic' | 'library' | 'dorm' | 'welfare' | 'admin' | 'sports';

/**
 * 캠퍼스 건물. 이름·좌표는 프론트 정적 데이터(campus.ts)이고,
 * apiId·noticeCount·followed 는 백엔드 /buildings 와 이름으로 맞춰 채운다 (building-map.ts).
 */
export interface Building {
	id: string;
	name: string;
	nameEn: string;
	category: BuildingCategory;
	lat: number;
	lng: number;
	/** 백엔드 건물 id. 없으면 팔로우·공지 연결을 할 수 없는 건물 */
	apiId?: number;
	noticeCount?: number;
	followed?: boolean;
}

export type Affiliation = 'undergrad' | 'grad' | 'staff';
export type EnrollmentStatus = 'enrolled' | 'leave' | 'graduated';
export type Language = 'ko' | 'en';
export type Theme = 'system' | 'light' | 'dark';

export interface UserProfile {
	affiliation: Affiliation;
	isInternational: boolean;
	status: EnrollmentStatus;
	grade: number | null; // 1~4 (5 이상은 초과학기)
	major: string;
	dormitory: boolean;
}

export interface UserSettings {
	notifyEnabled: boolean;
	theme: Theme;
	language: Language;
}

export interface User {
	id: string;
	nickname: string;
	profileImage?: string;
	/** null = 프로필 미설정(가입 직후) */
	profile: UserProfile | null;
	settings: UserSettings;
}

export interface TopDeadline {
	postId: string;
	title: string;
	dDay: number;
}

/** 홈 브리핑 (GET /home) */
export interface HomeData {
	newCount: number;
	/** 읽지 않은 공지 수 (최근 7일). 비로그인은 null */
	unreadCount: number | null;
	deadlineWeekCount: number;
	topDeadline: TopDeadline | null;
	todayMeals: Cafeteria[];
}
