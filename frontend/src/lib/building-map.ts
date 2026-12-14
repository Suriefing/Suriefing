/*
 * 프론트 건물(campus.ts, 실제 좌표·한영 이름) ↔ 백엔드 건물(DB, /buildings) 연결.
 *
 * 백엔드의 건물 id 는 DB 숫자라서 **이름**으로 맞춘다. 백엔드 시드
 * (backend/suriefing/shared/seed/buildings.py)가 campus.ts 와 같은 이름·좌표로 만들어져 있어
 * 대부분 그대로 연결된다. 이름이 다른 건물만 아래 표에 적는다.
 * 맞는 건물이 없으면(apiId 없음) 지도에는 보이지만 팔로우·관련 공지 연결은 되지 않는다.
 */
import { BUILDINGS } from './campus.ts';
import type { Building, CampusAlert } from './types.ts';

/**
 * 프론트 건물 id → 백엔드 건물 이름 (이름이 다른 경우만).
 * 지금은 모두 같다 (기숙사 A·B·C동도 2026-12-14 부터 프론트에서 '기숙사' 한 곳으로 합쳤다).
 */
export const API_BUILDING_NAME: Record<string, string> = {};

export interface ApiBuildingInfo {
	id: number;
	name: string;
	noticeCount: number;
	followed: boolean;
	alerts: CampusAlert[];
}

/** 정적 건물 목록에 백엔드 정보(id·공지 수·팔로우 여부)를 이름으로 합친다 */
export function mergeBuildings(api: ApiBuildingInfo[]): Building[] {
	const byName = new Map(api.map((b) => [b.name, b]));
	return BUILDINGS.map((b) => {
		const match = byName.get(API_BUILDING_NAME[b.id] ?? b.name);
		return match
			? {
					...b,
					apiId: match.id,
					noticeCount: match.noticeCount,
					followed: match.followed,
					alerts: match.alerts
				}
			: { ...b, noticeCount: 0, followed: false };
	});
}
