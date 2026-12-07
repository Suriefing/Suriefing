import type {
	Building,
	HomeData,
	MealDay,
	Channel,
	Notice,
	NoticePage,
	NoticeSort,
	ScheduleEvent,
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
	/** 회원 탈퇴 — 서버가 계정과 모든 개인 데이터(프로필·설정·일정·팔로우·읽음·알림 구독)를 삭제한다 */
	deleteAccount(): Promise<void>;

	getHome(): Promise<HomeData>;
	getChannels(): Promise<Channel[]>;
	getNotices(query?: NoticeQuery): Promise<NoticePage>;
	getNotice(id: string): Promise<Notice>;
	/** 읽음 처리 (로그인 사용자, 공지 상세를 열 때) */
	markRead(id: string): Promise<void>;

	getMonthEvents(year: number, month: number): Promise<ScheduleEvent[]>;
	getUpcoming(limit?: number): Promise<ScheduleEvent[]>;
	/** 공지를 일정에 담기. 이미 담았다면 기존 일정을 돌려준다 */
	saveNotice(postId: string): Promise<ScheduleEvent>;
	removeEvent(id: string): Promise<void>;

	/** date 가 속한 주(월~일) 식단 */
	getMealWeek(date: string): Promise<MealDay[]>;

	/** 정적 건물 목록 + 백엔드 정보(공지 수·팔로우 여부) */
	getBuildings(): Promise<Building[]>;
	setFollow(building: Building, follow: boolean): Promise<void>;

	getVapidKey(): Promise<string>;
	subscribePush(subscription: PushSubscriptionJSON): Promise<void>;
	unsubscribePush(endpoint: string): Promise<void>;
}
