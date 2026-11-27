/*
 * 수원대학교 캠퍼스 건물·시설 (정적 데이터)
 *
 * 출처: OpenStreetMap (© OpenStreetMap contributors, ODbL)
 *   - 2026-11-17 Overpass API 로 캠퍼스 범위의 이름 있는 건물·시설을 조회하고,
 *     지도(줌 17~18) 라벨과 위치를 대조함. 좌표는 각 건물 외곽선의 중심점.
 *   - 영문명은 OSM name:en 을 기준으로 다듬었고, 없는 것은 직접 번역함.
 * 건물이 새로 생기거나 이름이 바뀌면 이 파일만 고치면 된다.
 * id 는 백엔드 팔로우 API(/api/me/follows/:id)와 공유하므로 바꾸지 않는다.
 */
import type { Building } from './types.ts';

/** 캠퍼스 영역(OSM amenity=university) 중심 */
export const CAMPUS_CENTER: [number, number] = [37.20994, 126.97571];

export const BUILDINGS: Building[] = [
	// 행정·복지
	{
		id: 'hq',
		name: '대학본부',
		nameEn: 'University Headquarters',
		category: 'admin',
		lat: 37.20664,
		lng: 126.97654
	},
	{
		id: 'library',
		name: '중앙도서관',
		nameEn: 'Central Library',
		category: 'library',
		lat: 37.20859,
		lng: 126.97571
	},
	{
		id: 'student-union',
		name: '학생회관',
		nameEn: 'Student Union',
		category: 'welfare',
		lat: 37.20894,
		lng: 126.97791
	},
	{ id: 'rotc', name: 'ROTC', nameEn: 'ROTC', category: 'admin', lat: 37.20637, lng: 126.97502 },

	// 단과대학
	{
		id: 'sw',
		name: '지능형SW융합대학',
		nameEn: 'College of Intelligent SW Convergence',
		category: 'academic',
		lat: 37.2102,
		lng: 126.97519
	},
	{
		id: 'lifecare',
		name: '라이프케어사이언스대학',
		nameEn: 'College of Life Care Science',
		category: 'academic',
		lat: 37.20935,
		lng: 126.97471
	},
	{
		id: 'music-tech',
		name: '음악테크놀로지대학',
		nameEn: 'College of Music Technology',
		category: 'academic',
		lat: 37.21028,
		lng: 126.97244
	},
	{
		// OSM 에 이름 없는 건물(way 485980397). 공식 캠퍼스맵의 위치·모양으로 추정
		id: 'amaranth',
		name: '문화예술융합대학(아마랜스홀)',
		nameEn: 'Amaranth Hall (College of Culture and Arts)',
		category: 'academic',
		lat: 37.2114,
		lng: 126.97265
	},
	{
		id: 'humanities',
		name: '인문사회융합대학',
		nameEn: 'College of Humanities and Social Sciences',
		category: 'academic',
		lat: 37.21333,
		lng: 126.97896
	},
	{
		id: 'business-eng',
		name: '경영공학대학',
		nameEn: 'College of Business and Engineering',
		category: 'academic',
		lat: 37.21173,
		lng: 126.97097
	},
	{
		id: 'innovative-eng',
		name: '혁신공과대학',
		nameEn: 'College of Innovative Engineering',
		category: 'academic',
		lat: 37.21009,
		lng: 126.97948
	},
	{
		id: 'design-art',
		name: '디자인앤아트대학',
		nameEn: 'College of Design and Art',
		category: 'academic',
		lat: 37.208,
		lng: 126.97767
	},
	{
		id: 'global',
		name: '글로벌인재대학',
		nameEn: 'College of Global Talent',
		category: 'academic',
		lat: 37.20617,
		lng: 126.97613
	},
	{
		id: 'gym',
		name: '체육관',
		nameEn: 'Gymnasium',
		category: 'sports',
		lat: 37.2122,
		lng: 126.97892
	},

	// 강의동·연구동
	{
		id: 'social',
		name: '사회관',
		nameEn: 'Social Science Hall',
		category: 'academic',
		lat: 37.20918,
		lng: 126.9729
	},
	{
		id: 'eng1',
		name: '제1공학관',
		nameEn: 'Engineering Building 1',
		category: 'academic',
		lat: 37.20886,
		lng: 126.9795
	},
	{
		id: 'eng2',
		name: '제2공학관',
		nameEn: 'Engineering Building 2',
		category: 'academic',
		lat: 37.2084,
		lng: 126.97969
	},
	{
		id: 'eng3',
		name: '제3공학관',
		nameEn: 'Engineering Building 3',
		category: 'academic',
		lat: 37.20806,
		lng: 126.97998
	},
	{
		id: 'eng4',
		name: '제4공학관',
		nameEn: 'Engineering Building 4',
		category: 'academic',
		lat: 37.20704,
		lng: 126.97953
	},
	{
		id: 'ace',
		name: 'ACE교육관',
		nameEn: 'ACE Education Hall',
		category: 'academic',
		lat: 37.20896,
		lng: 126.97862
	},
	{
		id: 'fine-arts',
		name: '조형관',
		nameEn: 'Fine Arts Building',
		category: 'academic',
		lat: 37.2073,
		lng: 126.97825
	},
	{
		id: 'future',
		name: '미래혁신관',
		nameEn: 'Future Innovation Center',
		category: 'academic',
		lat: 37.21112,
		lng: 126.98002
	},
	{
		id: 'goun-institute',
		name: '고운첨단과학기술연구원',
		nameEn: 'Goun Advanced Science and Technology Research Institute',
		category: 'academic',
		lat: 37.20958,
		lng: 126.97978
	},

	// 기숙사
	{
		id: 'dorm-a',
		name: '고운기숙사 A동',
		nameEn: 'Goun Dormitory A',
		category: 'dorm',
		lat: 37.21055,
		lng: 126.97123
	},
	{
		id: 'dorm-b',
		name: '고운기숙사 B동',
		nameEn: 'Goun Dormitory B',
		category: 'dorm',
		lat: 37.21116,
		lng: 126.97083
	},
	{
		id: 'dorm-c',
		name: '고운기숙사 C동',
		nameEn: 'Goun Dormitory C',
		category: 'dorm',
		lat: 37.21091,
		lng: 126.97145
	},

	// 체육·야외 시설
	{
		id: 'stadium',
		name: '대운동장',
		nameEn: 'Main Field',
		category: 'sports',
		lat: 37.21081,
		lng: 126.9782
	},
	{
		id: 'futsal',
		name: '풋살장',
		nameEn: 'Futsal Court',
		category: 'sports',
		lat: 37.20999,
		lng: 126.97756
	},
	{
		id: 'basketball',
		name: '농구장',
		nameEn: 'Basketball Court',
		category: 'sports',
		lat: 37.20997,
		lng: 126.97834
	},
	{
		id: 'baseball',
		name: '야구장',
		nameEn: 'Baseball Field',
		category: 'sports',
		lat: 37.20796,
		lng: 126.97895
	},
	{
		id: 'tennis',
		name: '테니스장',
		nameEn: 'Tennis Courts',
		category: 'sports',
		lat: 37.20768,
		lng: 126.9761
	},
	{
		id: 'amphitheater',
		name: '야외음악당',
		nameEn: 'Outdoor Amphitheater',
		category: 'welfare',
		lat: 37.20994,
		lng: 126.97225
	}
];

/** 현재 언어에 맞는 건물 이름 */
export function buildingName(b: Building, lang: 'ko' | 'en'): string {
	return lang === 'en' ? b.nameEn : b.name;
}
