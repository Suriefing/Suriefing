import { api } from '#lib/api/index.ts';
import type { Notice, ScheduleEvent } from '#lib/types.ts';

const monthKey = (y: number, m: number) => `${y}-${String(m).padStart(2, '0')}`;

/**
 * 일정 상태.
 * - upcoming: 다가오는 일정 (홈·일정 화면)
 * - months: 달력용 월별 캐시
 * - saved: 이번 방문에서 공지 일정 담기를 바꾼 기록 (공지 목록의 '담음' 표시가 서버 응답보다 먼저 바뀌게)
 */
class Schedule {
	upcoming = $state<ScheduleEvent[]>([]);
	loaded = $state(false);
	months = $state<Record<string, ScheduleEvent[]>>({});
	/** 공지 id → 일정 id (담음) / null (뺌) */
	#saved = $state<Record<string, string | null>>({});

	async loadUpcoming() {
		try {
			this.upcoming = await api.getUpcoming(8);
		} catch {
			this.upcoming = [];
		}
		this.loaded = true;
	}

	/** 달력이 보여줄 달과 앞뒤 달(달력에 이어진 날짜가 보인다)을 받아 둔다 */
	async loadAround(year: number, month: number) {
		const targets = [-1, 0, 1].map((d) => {
			const date = new Date(year, month - 1 + d, 1);
			return { y: date.getFullYear(), m: date.getMonth() + 1 };
		});
		await Promise.all(
			targets
				.filter(({ y, m }) => !(monthKey(y, m) in this.months))
				.map(async ({ y, m }) => {
					try {
						this.months[monthKey(y, m)] = await api.getMonthEvents(y, m);
					} catch {
						this.months[monthKey(y, m)] = [];
					}
				})
		);
	}

	/** 받아 둔 모든 달의 일정 (기간 일정이 두 달에 걸치면 한 번만) */
	get monthEvents(): ScheduleEvent[] {
		const byId: Record<string, ScheduleEvent> = {};
		for (const list of Object.values(this.months)) for (const e of list) byId[e.id] = e;
		return Object.values(byId);
	}

	/** 로그인·로그아웃으로 개인 일정이 바뀌었을 때 */
	reset() {
		this.upcoming = [];
		this.months = {};
		this.#saved = {};
		this.loaded = false;
	}

	/** 담은 일정이 바뀌었으니 달력 캐시를 비우고 다가오는 일정을 다시 받는다 */
	async #refresh() {
		this.months = {};
		await this.loadUpcoming();
	}

	isSaved(notice: Notice): boolean {
		return notice.id in this.#saved ? this.#saved[notice.id] !== null : notice.saved;
	}

	/** 공지를 일정에 담거나 뺀다. 바뀐 뒤 담김 여부를 돌려준다 */
	async toggleNotice(notice: Notice): Promise<boolean> {
		const wasSaved = this.isSaved(notice);
		if (!wasSaved) {
			const event = await api.saveNotice(notice.id);
			this.#saved[notice.id] = event.id;
		} else {
			// 일정 id: 이번 방문에서 담은 것 → 공지 응답의 saved_event_id → (둘 다 없으면) 담기 API가 기존 일정을 돌려주므로 그걸로 얻는다
			const id =
				this.#saved[notice.id] ?? notice.savedEventId ?? (await api.saveNotice(notice.id)).id;
			await api.removeEvent(id);
			this.#saved[notice.id] = null;
		}
		await this.#refresh();
		return !wasSaved;
	}

	/** 일정 화면에서 일정 삭제 */
	async remove(event: ScheduleEvent) {
		await api.removeEvent(event.id);
		if (event.postId) this.#saved[event.postId] = null;
		await this.#refresh();
	}
}

export const schedule = new Schedule();
