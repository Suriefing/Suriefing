/*
 * 캠퍼스맵 상태 — 홈(home.svelte.ts)처럼 페이지 밖에 둬서, 건물의 공지를 보고
 * 뒤로 돌아와도 선택한 건물·필터·검색어·지도 위치와 받아 둔 건물 목록이 그대로 남는다.
 * 메모리에만 두므로 새로고침하면 처음 상태로 시작한다.
 */
import type { CampusAlert } from '#lib/building-alerts.ts';
import type { Building } from '#lib/types.ts';

/** 이보다 오래된 건물 목록·소식은 돌아왔을 때 새로 받는다 */
const FRESH_MS = 5 * 60_000;

export interface MapView {
	center: [number, number];
	zoom: number;
}

class MapState {
	/** 선택한 건물 id */
	selectedId = $state<string | null>(null);
	/** 건물 목록 필터 (전체 / 팔로우) */
	filter = $state<'all' | 'followed'>('all');
	/** 건물 검색어 */
	query = $state('');
	/** 사용자가 옮기거나 확대한 지도 위치 (없으면 캠퍼스 전체가 보이게 시작) */
	view: MapView | null = null;

	/** 받아 둔 건물 목록(팔로우 여부 포함)·캠퍼스 전체 소식 */
	buildings = $state<Building[] | null>(null);
	campusAlerts = $state<CampusAlert[]>([]);
	at = 0;
	/** 누구로 받은 상태인지 — 로그인 상태·계정이 바뀌면 팔로우가 달라지므로 초기화 (undefined = 아직 없음) */
	owner: string | null | undefined = undefined;

	isFresh() {
		return this.buildings !== null && Date.now() - this.at < FRESH_MS;
	}

	reset() {
		this.selectedId = null;
		this.filter = 'all';
		this.query = '';
		this.view = null;
		this.buildings = null;
		this.campusAlerts = [];
		this.at = 0;
	}
}

export const mapState = new MapState();
