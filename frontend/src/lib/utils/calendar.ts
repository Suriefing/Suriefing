/*
 * 달력 한 주(7칸)에 일정을 '막대'로 배치한다.
 * 기간 일정은 한 막대로 이어서 그리고(주를 넘어가면 다음 주에서 이어 그림), 겹치는 일정은 줄(lane)을 나눠 쌓는다.
 * 순수 함수라 화면과 무관하게 검증할 수 있다 (다른 모듈을 불러오지 않는다).
 */
import type { ScheduleEvent } from '../types.ts';

export interface Bar {
	event: ScheduleEvent;
	/** 이 주에서 막대가 시작하는 칸(0=일요일) */
	col: number;
	/** 차지하는 칸 수 */
	span: number;
	/** 몇 번째 줄인지(0부터) */
	lane: number;
	/** 일정이 실제로 이 칸에서 시작한다 (아니면 지난주에서 이어짐) */
	startsHere: boolean;
	/** 일정이 실제로 이 막대에서 끝난다 (아니면 다음 주로 이어짐) */
	endsHere: boolean;
}

export interface WeekLayout {
	/** 화면에 그릴 막대 (maxLanes 줄까지) */
	bars: Bar[];
	/** 그려진 줄 수 */
	lanes: number;
	/** 칸별로 줄 수 제한 때문에 가려진 일정 수 */
	hidden: number[];
}

/** YYYY-MM-DD → 날짜 번호(일 단위). 시간대 영향을 받지 않게 UTC 로 계산 */
const dayNumber = (iso: string) => {
	const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
	return Date.UTC(y, m - 1, d) / 86_400_000;
};

/**
 * @param week 그 주의 날짜 7개(YYYY-MM-DD, 일~토)
 * @param maxLanes 보여줄 최대 줄 수. 넘치는 일정은 hidden 에 센다
 */
export function layoutWeek(week: string[], events: ScheduleEvent[], maxLanes = 3): WeekLayout {
	const first = dayNumber(week[0]);
	const last = dayNumber(week[week.length - 1]);

	const segments = events
		.map((event) => {
			const start = dayNumber(event.date);
			return { event, start, end: Math.max(start, dayNumber(event.endDate ?? event.date)) };
		})
		.filter((s) => s.end >= first && s.start <= last)
		// 먼저 시작하는 것, 같으면 더 긴 것을 위쪽 줄에 둔다
		.sort(
			(a, b) =>
				a.start - b.start ||
				b.end - b.start - (a.end - a.start) ||
				a.event.title.localeCompare(b.event.title)
		);

	const laneEnd: number[] = []; // 줄마다 마지막으로 차지한 칸
	const all: Bar[] = [];
	for (const { event, start, end } of segments) {
		const col = Math.max(start, first) - first;
		const endCol = Math.min(end, last) - first;
		let lane = laneEnd.findIndex((e) => e < col);
		if (lane === -1) lane = laneEnd.length;
		laneEnd[lane] = endCol;
		all.push({
			event,
			col,
			span: endCol - col + 1,
			lane,
			startsHere: start >= first,
			endsHere: end <= last
		});
	}

	const hidden = Array.from({ length: week.length }, () => 0);
	for (const b of all) {
		if (b.lane < maxLanes) continue;
		for (let c = b.col; c < b.col + b.span; c++) hidden[c]++;
	}
	return {
		bars: all.filter((b) => b.lane < maxLanes),
		lanes: Math.min(laneEnd.length, maxLanes),
		hidden
	};
}

/** 배열을 n개씩 묶는다 (달력 날짜 → 주) */
export function chunk<T>(items: T[], n: number): T[][] {
	return Array.from({ length: Math.ceil(items.length / n) }, (_, i) =>
		items.slice(i * n, i * n + n)
	);
}
