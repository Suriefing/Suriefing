/*
 * 건물 층별 안내 (도면 + 호실)
 *
 * 원본: static/data/suwon_campusmap/<폴더>/info.json — 수원대 홈페이지 캠퍼스맵에서 수집한 데이터
 *   (https://www.suwon.ac.kr/index.html?menuno=657). 파일은 손대지 않고 여기서 화면용으로 변환한다.
 *
 * 도면 위 호실 위치(`도면표시호실.위치`)는 원본 사이트 기준 좌표다.
 * 원본은 960px 도면을 1320px 영역 가운데에 놓고 라벨을 찍었기 때문에 left 에서 180px 를 빼야
 * 도면 이미지 좌표가 된다 (여러 건물 도면에 겹쳐 보고 확인함).
 */
import { asset } from '$app/paths';

const ROOT = 'data/suwon_campusmap';
const PLAN_WIDTH = 960;
const LABEL_OFFSET_X = 180;

/** 우리 건물 id → 데이터 폴더 */
const FOLDERS: Record<string, string> = {
	humanities: '01_인문사회융합대학',
	future: '02_미래혁신관',
	'innovative-eng': '03_혁신공과대학',
	'goun-institute': '04_고운첨단과학기술연구원',
	eng1: '05_제1공학관',
	eng2: '06_제2공학관',
	eng3: '07_제3공학관',
	ace: '08_ACE교육관',
	eng4: '09_제4공학관',
	'fine-arts': '10_조형관',
	'design-art': '11_디자인앤아트대학',
	global: '12_글로벌인재대학',
	hq: '13_대학본부',
	'student-union': '14_학생회관',
	gym: '15_체육관',
	library: '16_중앙도서관',
	lifecare: '17_라이프케어사이언스대학',
	social: '18_사회관',
	sw: '19_지능형SW융합대학',
	'music-tech': '22_음악테크놀로지대학',
	amaranth: '23_문화예술융합대학(아마랜스홀)',
	'business-eng': '25_경영공학대학',
	rotc: '26_ROTC'
};

export function hasFloors(buildingId: string): boolean {
	return buildingId in FOLDERS;
}

export interface Room {
	code: string;
	no: string;
	name: string;
}

export interface RoomPin {
	code: string;
	/** 도면 너비 대비 비율 (0~1) */
	x: number;
	/**
	 * 도면을 폭 960px 로 줄여 표시한 화면 기준 px (이미지 높이를 알아야 비율로 바꿀 수 있어 px 로 둔다).
	 * 폭이 960 이 아닌 도면은 높이도 960폭 기준으로 환산해 나눈다 (FloorGuide 의 planHeight)
	 */
	y: number;
}

export interface Floor {
	/** 정렬·표시용 짧은 이름: B2, B1, 1F … RF */
	short: string;
	/** 원본 이름: 지하1층, 1층, 옥상(99) */
	name: string;
	image: string | null;
	rooms: Room[];
	pins: RoomPin[];
}

export interface BuildingFloors {
	floors: Floor[];
	roomCount: number;
}

/* ── 원본 형식 ─────────────────────── */

interface RawFloor {
	층: string;
	도면?: { 파일: string }[];
	호실?: { 호실번호: string; 호실명: string; 호실코드: string }[];
	도면표시호실?: { 호실코드: string; 위치: string }[];
}

interface RawBuilding {
	층: RawFloor[];
}

/** 지하1층 → B1, 3층 → 3F, 옥상 → RF. order 는 아래층부터 */
function parseFloorName(name: string): { short: string; order: number } {
	const basement = name.match(/지하\s*(\d+)/);
	if (basement) return { short: `B${basement[1]}`, order: -Number(basement[1]) };
	if (name.includes('옥상')) return { short: 'RF', order: 1000 };
	const n = name.match(/(\d+)\s*층/);
	if (n) return { short: `${n[1]}F`, order: Number(n[1]) };
	return { short: name, order: 999 };
}

/** 자리표시용 호실(000, '도서관1층000' 등)은 뺀다 */
const isPlaceholder = (r: { 호실번호: string; 호실명: string }) =>
	r.호실번호 === '000' || /000$/.test(r.호실명);

function convert(folder: string, raw: RawBuilding): BuildingFloors {
	const floors = raw.층
		.map((f) => {
			const { short, order } = parseFloorName(f.층);
			const seen = new Set<string>();
			const rooms = (f.호실 ?? [])
				.filter((r) => !isPlaceholder(r) && !seen.has(r.호실코드) && !!seen.add(r.호실코드))
				.map((r) => ({ code: r.호실코드, no: r.호실번호, name: r.호실명.trim() }));
			const codes = new Set(rooms.map((r) => r.code));
			const pinned = new Set<string>();
			// 원본에 같은 호실 라벨이 두 번 찍힌 곳이 있어(큰 방 등) 첫 번째만 쓴다
			const pins = (f.도면표시호실 ?? []).flatMap((p) => {
				if (!codes.has(p.호실코드) || pinned.has(p.호실코드)) return [];
				pinned.add(p.호실코드);
				const top = Number(p.위치.match(/top:\s*(-?\d+)/)?.[1]);
				const left = Number(p.위치.match(/left:\s*(-?\d+)/)?.[1]);
				if (Number.isNaN(top) || Number.isNaN(left)) return [];
				return [{ code: p.호실코드, x: (left - LABEL_OFFSET_X) / PLAN_WIDTH, y: top }];
			});
			const file = f.도면?.[0]?.파일;
			return {
				order,
				floor: {
					short,
					name: f.층,
					image: file ? asset(encodeURI(`${ROOT}/${folder}/${file}`) as never) : null,
					rooms,
					pins
				}
			};
		})
		.sort((a, b) => a.order - b.order)
		.map((x) => x.floor);
	return { floors, roomCount: floors.reduce((n, f) => n + f.rooms.length, 0) };
}

const cache = new Map<string, Promise<BuildingFloors>>();

/** 건물 층별 데이터 (없으면 null). 건물당 한 번만 받는다 */
export function loadFloors(buildingId: string): Promise<BuildingFloors> | null {
	const folder = FOLDERS[buildingId];
	if (!folder) return null;
	let p = cache.get(buildingId);
	if (!p) {
		p = fetch(asset(encodeURI(`${ROOT}/${folder}/info.json`) as never))
			.then((r) => {
				if (!r.ok) throw new Error(`floors ${buildingId}: ${r.status}`);
				return r.json() as Promise<RawBuilding>;
			})
			.then((raw) => convert(folder, raw));
		p.catch(() => cache.delete(buildingId));
		cache.set(buildingId, p);
	}
	return p;
}

export const PLAN_WIDTH_PX = PLAN_WIDTH;
