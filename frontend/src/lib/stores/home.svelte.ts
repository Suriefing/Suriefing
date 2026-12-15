/*
 * 홈 공지 목록 상태 — 페이지 밖에 둬서, 공지를 열었다가 뒤로 돌아와도
 * 정렬·채널·검색어·세부 필터와 불러온 목록(더 보기 포함)이 그대로 남는다.
 * 목록이 바로 그려지므로 브라우저가 스크롤 위치도 되살린다.
 */
import type { Affiliation, Notice, NoticeSort } from '#lib/types.ts';

/** 이보다 오래된 목록은 돌아왔을 때 새로 받는다 */
const FRESH_MS = 5 * 60_000;

interface CachedList {
	/** 어떤 조건(사용자·정렬·필터)으로 받은 목록인지 */
	key: string;
	items: Notice[];
	total: number;
	page: number;
	at: number;
}

class HomeState {
	sort = $state<NoticeSort>('importance');
	channel = $state<string | null>(null);
	/** 검색창 입력값 */
	query = $state('');
	/** 입력이 멈춘 뒤(0.3초) 실제로 검색하는 값 */
	search = $state('');
	/** 세부 필터: 맞춤 공지만 / 중요(긴급·필수) 공지만 / 읽지 않은 공지만(최근 7일) */
	forMe = $state(false);
	important = $state(false);
	unread = $state(false);
	/** 별표 저장한 공지만 */
	bookmarked = $state(false);
	/** 대상자 필터: 고른 대상 중 하나라도 해당하는 공지 (교직원·대학원생·재학생) */
	audience = $state<Affiliation[]>([]);
	/** 재학생을 골랐을 때 학년 (1~4, 5 = 초과학기). 비우면 모든 학년 */
	grades = $state<number[]>([]);

	/** 숨겨 두는 세부 필터(저장한 공지만·대상) 영역을 펼쳤는지 — 필터 초기화와 무관 */
	filterOpen = $state(false);

	/** 세부 필터·대상자 필터를 모두 끈다 */
	clearFilters() {
		this.forMe = this.important = this.unread = this.bookmarked = false;
		this.audience = [];
		this.grades = [];
		this.channel = null;
		this.query = this.search = '';
	}

	list = $state<CachedList | null>(null);

	/** key 조건의 목록이 있고 아직 새것이면 */
	isFresh(key: string) {
		return this.list?.key === key && Date.now() - this.list.at < FRESH_MS;
	}

	/** 공지 상세를 열면 목록에서도 읽음으로 (다시 받지 않아도 하늘색 점이 사라지게) */
	markRead(id: string) {
		const n = this.list?.items.find((x) => x.id === id);
		if (n && n.read === false) n.read = true;
	}

	/** 로그아웃 등으로 개인화 결과가 바뀌었을 때 */
	clearList() {
		this.list = null;
	}
}

export const homeState = new HomeState();
