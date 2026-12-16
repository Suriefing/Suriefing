import type {
	Building,
	HomeData,
	MealDay,
	Channel,
	Notice,
	NoticePage,
	NoticeSort,
	ScheduleEvent,
	CampusAlert,
	Affiliation,
	User,
	UserProfile,
	UserSettings
} from '#lib/types.ts';

export interface NoticeQuery {
	sort?: NoticeSort;
	/** 채널 key (notice_main, dorm …). 없으면 전체 */
	channel?: string | null;
	/** 백엔드 건물 id */
	buildingId?: number;
	/** 검색어 (제목·요약·본문) */
	q?: string;
	/** 긴급·필수(중요) 공지만 */
	important?: boolean;
	/** 내 정보와 맞는(맞춤) 공지만 (로그인 필요) */
	forMe?: boolean;
	/** 읽지 않은 공지만 (최근 7일, 로그인 필요) */
	unread?: boolean;
	/** 별표 저장한 공지만 (로그인 필요) */
	bookmarked?: boolean;
	/** 대상자: 고른 대상 중 하나라도 해당하는 공지 + 대상 제한 없는 공지 (여러 개 가능) */
	affiliations?: Affiliation[];
	/** 재학생의 학년 1~4, 5 = 초과학기 (여러 개 가능) */
	grades?: number[];
	page?: number;
	size?: number;
}

/** 목업과 실제 API가 같이 따르는 인터페이스 */
export interface Api {
	/** 로그인 안 돼 있으면 null */
	getMe(): Promise<User | null>;
	/** 카카오 로그인 시작 (페이지 이동) */
	login(): void;
	/** 개발용 로그인 (백엔드 DEV_LOGIN_ENABLED=true 일 때) */
	devLogin(nickname: string): Promise<void>;
	logout(): Promise<void>;
	updateProfile(profile: UserProfile): Promise<User>;
	updateSettings(settings: Partial<UserSettings>): Promise<User>;
	/**
	 * 회원 탈퇴 시작. 카카오 재로그인 주소를 돌려주면 그리로 이동해 본인 확인을 마쳐야 탈퇴된다
	 * (서버가 카카오 연결 끊기 + 계정·개인 데이터 삭제 후 /auth/callback?withdrawn=1 로 돌려보낸다).
	 * null 이면 이미 삭제됐다 (카카오 연결이 없는 개발용 계정·목업)
	 */
	startWithdraw(): Promise<string | null>;

	getHome(): Promise<HomeData>;
	getChannels(): Promise<Channel[]>;
	getNotices(query?: NoticeQuery): Promise<NoticePage>;
	getNotice(id: string): Promise<Notice>;
	/** 별표 저장·해제 (로그인 필요, 여러 번 불러도 안전) */
	setBookmark(id: string, on: boolean): Promise<void>;
	/** 읽음 처리 (로그인 사용자, 공지 상세를 열 때) */
	markRead(id: string): Promise<void>;

	getMonthEvents(year: number, month: number): Promise<ScheduleEvent[]>;
	getUpcoming(limit?: number): Promise<ScheduleEvent[]>;
	/** 공지를 일정에 담기. 이미 담았다면 기존 일정을 돌려준다 */
	saveNotice(postId: string): Promise<ScheduleEvent>;
	/** 공지 안의 활동을 일정에 담기. 이미 담았다면 기존 일정을 돌려준다 */
	/** 활동을 일정에 담는다. sessionIds 를 주면 그 세부 일정만 (생략하면 전체) */
	saveActivity(activityId: string, sessionIds?: string[]): Promise<ScheduleEvent>;
	/** 담은 일정 삭제 (일정 전체 — 세부 일정 줄도 함께) */
	removeEvent(id: string): Promise<void>;

	/** date 가 속한 주(월~일) 식단 */
	getMealWeek(date: string): Promise<MealDay[]>;

	/** 캠퍼스 전체 소식 (특정 건물이 없는 정전·단수, 축제 등) */
	getCampusAlerts(): Promise<CampusAlert[]>;

	/** 정적 건물 목록 + 백엔드 정보(공지 수·팔로우 여부·건물 소식) */
	getBuildings(): Promise<Building[]>;
	setFollow(building: Building, follow: boolean): Promise<void>;

	getVapidKey(): Promise<string>;
	subscribePush(subscription: PushSubscriptionJSON): Promise<void>;
	unsubscribePush(endpoint: string): Promise<void>;
}
