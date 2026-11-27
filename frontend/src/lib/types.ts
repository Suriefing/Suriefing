/*
 * 도메인 타입 — ⚠️ 백엔드 응답 스키마가 확정되기 전의 임시 정의.
 * 백엔드와 합의하면 이 파일부터 맞춘다.
 */

export type ChannelId = 'general' | 'dorm' | 'career' | 'library' | 'scholarship' | 'it';

export interface Channel {
	id: ChannelId;
	label: string;
}

export type Importance = 'high' | 'normal' | 'low';

export interface Notice {
	id: string;
	channel: ChannelId;
	title: string;
	/** LLM 한 줄 요약 */
	summary: string;
	/** LLM 핵심 정리 (상세 화면) */
	points: string[];
	/** 대상 (예: '재학생', '기숙사생', '3·4학년') */
	targets: string[];
	importance: Importance;
	/** 정렬용 중요도 점수 0~100 (개인화 반영은 백엔드) */
	score: number;
	postedAt: string; // ISO
	/** 신청 마감 등 핵심 날짜 (YYYY-MM-DD) */
	deadline?: string;
	/** 학교 홈페이지 원문 링크 */
	url: string;
	/** 관련 건물 */
	buildingId?: string;
	/** 로그인 사용자가 읽었는지 (서버 저장). 비로그인은 항상 없음 */
	read?: boolean;
	/**
	 * 사용자 설정과 맞는 이유 (서버 계산). 비어 있거나 없으면 맞춤 공지 아님.
	 * 여러 개면 앞쪽이 대표 이유.
	 */
	matches?: MatchReason[];
}

/** 맞춤 공지 이유 — 유저 설정 항목과 1:1 */
export type MatchReason = 'dorm' | 'grade' | 'status' | 'major' | 'international' | 'building';

/** importance: 중요도순 / latest: 최신순 / deadline: 마감 임박순(지난 마감·마감 없음은 뒤로) */
export type NoticeSort = 'importance' | 'latest' | 'deadline';

export type EventSource = 'notice' | 'academic' | 'personal';

export interface ScheduleEvent {
	id: string;
	title: string;
	date: string; // YYYY-MM-DD
	endDate?: string; // YYYY-MM-DD (기간 일정)
	source: EventSource;
	noticeId?: string;
	channel?: ChannelId;
}

export type MealTime = 'breakfast' | 'lunch' | 'dinner';

export interface MealMenu {
	time: MealTime;
	items: string[];
	price?: number;
	hours?: string;
}

export interface Cafeteria {
	id: string;
	name: string;
	location: string;
	meals: MealMenu[];
}

export interface Building {
	id: string;
	name: string;
	nameEn: string;
	category: BuildingCategory;
	lat: number;
	lng: number;
}

export type BuildingCategory = 'academic' | 'library' | 'dorm' | 'welfare' | 'admin' | 'sports';

export type Affiliation = 'undergrad' | 'grad' | 'staff';
export type EnrollmentStatus = 'enrolled' | 'leave' | 'graduated';
export type Language = 'ko' | 'en';

export interface UserProfile {
	affiliation: Affiliation;
	isInternational: boolean;
	status: EnrollmentStatus;
	grade: number | null; // 1~4 (5 이상은 초과학기)
	major: string;
	dormitory: boolean;
	language: Language;
}

export interface User {
	id: string;
	nickname: string;
	profileImage?: string;
	profile: UserProfile | null; // null = 온보딩 미완료
	followedBuildings: string[];
}
