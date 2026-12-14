/*
 * 캠퍼스맵 '건물 소식' — 건물별 현재 상태(정전·단수·인터넷 장애·공사)와 축제·행사.
 *
 * 백엔드에 상태 전용 데이터가 아직 없어서 **최근 공지**에서 찾는다.
 *  1. 종류마다 검색어로 공지를 찾는다 (GET /posts?q=, 최신순)
 *  2. 제목·요약에 검색어가 있고, 최근(ALERT_DAYS) 공지이거나 마감일이 아직 안 지난 것만 남긴다
 *  3. 공지에 연결된 건물(백엔드가 공지 본문의 건물 이름으로 연결)에 붙인다.
 *     연결된 건물이 없으면 '캠퍼스 전체' 소식으로 둔다
 * 공지 기반 추정이라 화면에 '최근 공지 기준'이라고 밝힌다.
 */
import { api } from '#lib/api/index.ts';
import type { Notice } from '#lib/types.ts';
import { addDays, startOfDay, toISODate } from '#lib/utils/date.ts';

export type AlertKind = 'power' | 'water' | 'network' | 'construction' | 'event';

/** 종류별 검색어. 화면에 보이는 순서이기도 하다 (먼저 나온 종류가 더 급한 것) */
const KINDS: { kind: AlertKind; words: string[] }[] = [
	{ kind: 'power', words: ['정전'] },
	{ kind: 'water', words: ['단수'] },
	{ kind: 'network', words: ['인터넷', '네트워크', '와이파이'] },
	{ kind: 'construction', words: ['공사'] },
	{ kind: 'event', words: ['축제'] }
];

/** 이 기간 안에 올라온 공지만 '현재' 소식으로 본다 (마감일이 남은 공지는 기간과 상관없이) */
const ALERT_DAYS = 14;

export interface BuildingAlert {
	kind: AlertKind;
	notice: Notice;
}

export interface CampusAlerts {
	/** 백엔드 건물 id → 소식 (종류 순) */
	byBuilding: Map<number, BuildingAlert[]>;
	/** 연결된 건물이 없는 소식 (축제 등 캠퍼스 전체) */
	campus: BuildingAlert[];
}

const KIND_ORDER = KINDS.map((k) => k.kind);
const byKind = (a: BuildingAlert, b: BuildingAlert) =>
	KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind);

function isCurrent(n: Notice): boolean {
	const today = toISODate(startOfDay());
	if (n.deadline) return n.deadline >= today;
	return n.postedAt >= addDays(startOfDay(), -ALERT_DAYS).toISOString();
}

export async function loadCampusAlerts(): Promise<CampusAlerts> {
	const searches = KINDS.flatMap(({ kind, words }) =>
		words.map(async (word) => {
			const page = await api.getNotices({ q: word, sort: 'latest', size: 20 });
			// 본문에 지나가듯 나온 단어는 빼고, 제목·요약에 있는 것만
			return page.items
				.filter((n) => `${n.title} ${n.summary ?? ''}`.includes(word) && isCurrent(n))
				.map((notice) => ({ kind, notice }));
		})
	);
	const results = (await Promise.allSettled(searches)).flatMap((r) =>
		r.status === 'fulfilled' ? r.value : []
	);

	// 같은 공지가 여러 검색어에 걸리면 앞 종류(더 급한 것) 하나로
	const seen = new Set<string>();
	const alerts = results.sort(byKind).filter(({ notice }) => {
		if (seen.has(notice.id)) return false;
		seen.add(notice.id);
		return true;
	});

	const byBuilding = new Map<number, BuildingAlert[]>();
	const campus: BuildingAlert[] = [];
	for (const a of alerts) {
		if (!a.notice.buildings.length) {
			campus.push(a);
			continue;
		}
		for (const b of a.notice.buildings) {
			const list = byBuilding.get(b.id) ?? [];
			list.push(a);
			byBuilding.set(b.id, list);
		}
	}
	return { byBuilding, campus };
}

/** 건물의 소식 종류 (중복 없이, 급한 순) */
export function alertKinds(alerts: BuildingAlert[] | undefined): AlertKind[] {
	return [...new Set((alerts ?? []).map((a) => a.kind))];
}
