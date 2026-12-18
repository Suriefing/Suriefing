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
	/** 1~4, 5 = 초과학기 */
	grades: number[];
	/** 학적 enrolled·leave·graduated (빈 배열 = 제한 없음) */
	statuses: string[];
	majors: string[];
	dormOnly: boolean;
	internationalOnly: boolean;
	/** 셔틀버스 이용자 대상 */
	shuttleOnly: boolean;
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
	/**
	 * 하단 '일정에 추가' 버튼이 담는 활동 id — 대표 활동, 없으면 날짜 있는 활동이 하나뿐일 때 그 활동.
	 * 없으면 활동이 없거나 여럿 (공지 단위로 마감일을 담거나 버튼을 숨긴다)
	 */
	scheduleActivityId?: string;
	/** 읽음 여부(로그인 시). 읽은 공지는 목록에서 제목을 흐리게 표시한다 */
	read?: boolean;
	/** 별표 저장 여부(로그인 시) */
	bookmarked?: boolean;
	/* 상세에서만 */
	/** 활동별 일정 — 있으면 공지 단위가 아니라 활동마다 일정에 담는다 */
	activities?: NoticeActivity[];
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

/**
 * 일정 한 줄.
 * 활동에 세부 일정(일차별 정전, 건물별 단수 등)이 있으면 서버가 **같은 id 로 세부 일정마다 한 줄**을 준다.
 * 화면 목록의 key 는 id 가 아니라 eventKey() 로 만든다 (학사일정과 내 일정의 id 도 겹칠 수 있다)
 */
export interface ScheduleEvent {
	/** 일정 id — 삭제할 때 쓴다 (두 줄이 같은 id) */
	id: string;
	kind: EventKind;
	title: string;
	date: string; // YYYY-MM-DD
	endDate?: string; // YYYY-MM-DD (기간 일정)
	postId?: string;
	memo?: string;
	activityId?: string;
	/** 'HH:MM' — 시작일의 시각 / 종료일(없으면 시작일)의 시각 */
	startTime?: string;
	endTime?: string;
	location?: string;
	/** 시설·행사 소식 종류 (정전·단수 등 세부 일정) */
	alertKind?: AlertKind;
	/** 세부 일정이 본교 전체 대상 */
	campusWide?: boolean;
	/** 세부 일정이 적용되는 건물 (건물별 단수 등) */
	buildings?: BuildingRef[];
	/** 세부 일정 줄의 구분 이름 ('1차', '2회차', 공연 이름 등). 건물별 일정표처럼 필요 없으면 없다 */
	sessionLabel?: string;
	/** 이 일정이 담고 있는 세부 일정 id (활동을 세부 일정째 담았을 때) */
	sessionIds?: string[];
}

/**
 * 화면 목록에서 일정 한 줄을 구분하는 key.
 * 같은 일정(id)이 세부 일정(일차·건물별)마다 여러 줄로 오므로
 * 날짜·시각·장소·건물까지 넣어 구분한다
 */
export const eventKey = (e: ScheduleEvent) =>
	[
		e.kind,
		e.id,
		e.date,
		e.startTime ?? '',
		e.location ?? '',
		(e.buildings ?? []).map((b) => b.id).join(',')
	].join(':');

/** 소식 종류: 정전·단수·인터넷·공사·축제/행사·개방(시험기간 열람실 24시간 개방, 기숙사 통금 해제 등) */
export type AlertKind = 'power' | 'water' | 'network' | 'construction' | 'event' | 'open';

/** 건물(또는 캠퍼스 전체)의 소식 하나 — 백엔드가 공지 분석의 세부 일정에서 만든다 */
export interface CampusAlert {
	kind: AlertKind;
	/** 원래 공지 id — 공지 없이 수동으로 등록한 소식(공사 등)은 없다 */
	postId?: string;
	/** 공지 제목 */
	title: string;
	/** 활동 이름 (예: '물탱크 청소 단수') */
	activityTitle: string;
	startDate: string;
	/** 없으면 종료일 미정 (진행 중) */
	endDate?: string;
	startTime?: string;
	endTime?: string;
	/** 공지에 적힌 건물·장소 원문 */
	location?: string;
	/** 오늘이 기간 안이면 true, 곧 시작할 소식이면 false */
	active: boolean;
}

/** 활동의 세부 일정 한 줄 (건물별 단수, 일차별 정전 등) */
export interface ActivitySession {
	/** 세부 일정 id — 골라서 담을 때 (백엔드 배포 전에는 없다) */
	id?: string;
	/** 줄의 구분 이름 ('1차', 공연 이름 등) — 없으면 그리지 않는다 */
	label?: string;
	startDate: string;
	endDate?: string;
	startTime?: string;
	endTime?: string;
	location?: string;
	campusWide: boolean;
	buildings: BuildingRef[];
}

/** 공지 안의 활동 하나 (공지 상세에서만). 일정에는 활동 단위로 담는다 */
export interface NoticeActivity {
	id: string;
	/** 캘린더용 짧은 일정명 (신청 기간이면 '… 신청'·'접수'·'제출'이 붙어 있다) */
	title: string;
	/** 없고 endDate 만 있으면 '마감만 있는 일정' (endDate·endTime 이 마감) */
	startDate?: string;
	endDate?: string;
	startTime?: string;
	endTime?: string;
	location?: string;
	alertKind?: AlertKind;
	/** 세부 일정 (같은 활동이 날짜·시간·건물을 달리해 여러 번) — 없으면 빈 목록 */
	sessions: ActivitySession[];
	saved: boolean;
	savedEventId?: string;
	/** 담은 세부 일정 id (담았고 세부 일정이 있을 때만). 예전에 전체로 담은 일정은 서버가 전체 id 를 준다 */
	savedSessionIds?: string[];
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
	/** 그날 식단이 없을 때 보여 줄 안내 (예: '방학 중에는 학생식당을 운영하지 않아요') */
	message?: string;
	/** 식단은 있지만 운영 시간 변경 등 안내 — 식당 이름 아래에 작게 */
	notice?: string;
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
	/** 이름 아래 보조 설명 (예: 기숙사 → 고운학사 A·B·C동). 검색에도 쓴다 */
	subtitle?: string;
	subtitleEn?: string;
	category: BuildingCategory;
	lat: number;
	lng: number;
	/** 백엔드 건물 id. 없으면 팔로우·공지 연결을 할 수 없는 건물 */
	apiId?: number;
	noticeCount?: number;
	followed?: boolean;
	/** 건물 소식 (진행 중이거나 30일 안에 시작하는 것, 날짜순) */
	alerts?: CampusAlert[];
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
	/** 셔틀버스 이용 — 셔틀버스 공지를 중요하게 (백엔드 shuttle_user) */
	shuttle: boolean;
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
