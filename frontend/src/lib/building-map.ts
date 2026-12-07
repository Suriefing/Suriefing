/*
 * 프론트 건물(campus.ts, 실제 좌표·한영 이름) ↔ 백엔드 건물(DB, /buildings) 연결.
 *
 * 백엔드의 건물 id 는 DB 숫자라서, 이름으로 맞춘다. 맞는 건물이 없으면(apiId 없음)
 * 지도에는 보이지만 팔로우·관련 공지 연결은 되지 않는다.
 * 백엔드 시드(backend/suriefing/shared/seed/buildings.py)가 campus.ts 기준으로 바뀌면
 * 이 표 대신 이름이 같아지므로 항목을 지워도 된다.
 */
import { BUILDINGS } from './campus.ts';
import type { Building } from './types.ts';

/** 프론트 건물 id → 백엔드 건물 이름 */
export const API_BUILDING_NAME: Record<string, string> = {
	hq: '대학본부',
	library: '중앙도서관',
	'student-union': '학생회관',
	rotc: 'ROTC',
	sw: '지능형SW융합대학',
	lifecare: '라이프케어사이언스대학',
	'music-tech': '음악테크놀로지대학',
	humanities: '인문사회융합대학',
	'business-eng': '경영공학대학',
	'innovative-eng': '혁신공학대학', // 프론트: 혁신공과대학
	'design-art': '디자인앤아트대학',
	global: '글로벌인재대학',
	gym: '체육관',
	eng1: '제1공학관',
	eng2: '제2공학관',
	eng3: '제3공학관',
	eng4: '제4공학관',
	future: '미래관', // 프론트: 미래혁신관
	'dorm-a': '기숙사',
	'dorm-b': '기숙사',
	'dorm-c': '기숙사'
};

export interface ApiBuildingInfo {
	id: number;
	name: string;
	noticeCount: number;
	followed: boolean;
}

/** 정적 건물 목록에 백엔드 정보(id·공지 수·팔로우 여부)를 이름으로 합친다 */
export function mergeBuildings(api: ApiBuildingInfo[]): Building[] {
	const byName = new Map(api.map((b) => [b.name, b]));
	return BUILDINGS.map((b) => {
		const match = byName.get(API_BUILDING_NAME[b.id] ?? '');
		return match
			? { ...b, apiId: match.id, noticeCount: match.noticeCount, followed: match.followed }
			: { ...b, noticeCount: 0, followed: false };
	});
}
