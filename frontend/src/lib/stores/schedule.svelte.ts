import { api } from '#lib/api/index.ts';
import { eventKey, type Notice, type NoticeActivity, type ScheduleEvent } from '#lib/types.ts';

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
	/** 활동 id → 일정 id (담음) / null (뺌) */
	#savedActivities = $state<Record<string, string | null>>({});
	/** 활동 id → 담은 세부 일정 id (세부 일정째 담았거나 고른 줄을 바꿨을 때) / null (뺌) */
	#savedSessions = $state<Record<string, string[] | null>>({});

	async loadUpcoming() {
		try {
			// 같은 줄(같은 key)이 두 번 오면 화면 목록 key 가 겹치므로 하나로
			const byKey: Record<string, ScheduleEvent> = {};
			for (const e of await api.getUpcoming(8)) byKey[eventKey(e)] = e;
			this.upcoming = Object.values(byKey);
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

	/**
	 * 받아 둔 모든 달의 일정 (기간 일정이 두 달에 걸치면 한 번만).
	 * id 가 아니라 eventKey 로 합친다 — 활동 일정은 같은 id 로 신청·활동 두 줄이 온다
	 */
	get monthEvents(): ScheduleEvent[] {
		const byKey: Record<string, ScheduleEvent> = {};
		for (const list of Object.values(this.months)) for (const e of list) byKey[eventKey(e)] = e;
		return Object.values(byKey);
	}

	/** 로그인·로그아웃으로 개인 일정이 바뀌었을 때 */
	reset() {
		this.upcoming = [];
		this.months = {};
		this.#saved = {};
		this.#savedActivities = {};
		this.#savedSessions = {};
		this.loaded = false;
	}

	/** 담은 일정이 바뀌었으니 달력 캐시를 비우고 다가오는 일정을 다시 받는다 */
	async #refresh() {
		this.months = {};
		await this.loadUpcoming();
	}

	/**
	 * 공지 목록의 '일정' 버튼 상태. 공지의 schedule_activity_id 활동을 담은 것과 같은 일정이라
	 * 이번 방문에서 그 활동을 담고 뺀 기록이 있으면 그걸 따른다 (상세와 목록이 어긋나지 않게)
	 */
	isSaved(notice: Notice): boolean {
		const a = notice.scheduleActivityId;
		if (a && a in this.#savedActivities) return this.#savedActivities[a] !== null;
		return notice.id in this.#saved ? this.#saved[notice.id] !== null : notice.saved;
	}

	/** 공지를 일정에 담거나 뺀다. 바뀐 뒤 담김 여부를 돌려준다 */
	async toggleNotice(notice: Notice): Promise<boolean> {
		const wasSaved = this.isSaved(notice);
		const a = notice.scheduleActivityId;
		if (!wasSaved) {
			// 활동이 있는 공지는 서버가 schedule_activity_id 의 활동을 담는다 (전체 세부 일정)
			const event = await api.saveNotice(notice.id);
			this.#saved[notice.id] = event.id;
			if (event.activityId) {
				this.#savedActivities[event.activityId] = event.id;
				this.#savedSessions[event.activityId] = event.sessionIds ?? null;
			}
		} else {
			// 일정 id: 이번 방문에서 담은 것 → 공지 응답의 saved_event_id → (둘 다 없으면) 담기 API가 기존 일정을 돌려주므로 그걸로 얻는다
			const id =
				this.#saved[notice.id] ??
				(a ? this.#savedActivities[a] : null) ??
				notice.savedEventId ??
				(await api.saveNotice(notice.id)).id;
			await api.removeEvent(id);
			this.#saved[notice.id] = null;
			if (a) {
				this.#savedActivities[a] = null;
				this.#savedSessions[a] = null;
			}
		}
		await this.#refresh();
		return !wasSaved;
	}

	isActivitySaved(activity: NoticeActivity): boolean {
		return activity.id in this.#savedActivities
			? this.#savedActivities[activity.id] !== null
			: activity.saved;
	}

	/**
	 * 공지 안의 활동을 일정에 담거나 뺀다 (세부 일정 줄은 같이 생기고 같이 지워진다).
	 * 담을 때 sessionIds 를 주면 그 세부 일정만 담는다
	 */
	async toggleActivity(activity: NoticeActivity, sessionIds?: string[]): Promise<boolean> {
		const wasSaved = this.isActivitySaved(activity);
		if (!wasSaved) {
			const event = await api.saveActivity(activity.id, sessionIds);
			this.#savedActivities[activity.id] = event.id;
			this.#savedSessions[activity.id] = event.sessionIds ?? sessionIds ?? null;
		} else {
			const id =
				this.#savedActivities[activity.id] ??
				activity.savedEventId ??
				(await api.saveActivity(activity.id)).id;
			await api.removeEvent(id);
			this.#savedActivities[activity.id] = null;
			this.#savedSessions[activity.id] = null;
		}
		await this.#refresh();
		return !wasSaved;
	}

	/**
	 * 담은 활동의 세부 일정 id (담지 않았으면 빈 목록).
	 * 어느 줄을 담았는지 모르면(서버 배포 전 등) 전체를 담은 것으로 본다
	 */
	savedSessionIds(activity: NoticeActivity): string[] {
		if (!this.isActivitySaved(activity)) return [];
		const ids =
			activity.id in this.#savedSessions
				? this.#savedSessions[activity.id]
				: activity.savedSessionIds;
		return ids?.length ? ids : activity.sessions.flatMap((x) => (x.id ? [x.id] : []));
	}

	/** 이미 담은 활동의 세부 일정을 고른 줄로 바꾼다 (같은 일정 id, 서버가 기간을 다시 계산) */
	async changeSessions(activity: NoticeActivity, sessionIds: string[]) {
		const event = await api.saveActivity(activity.id, sessionIds);
		this.#savedActivities[activity.id] = event.id;
		this.#savedSessions[activity.id] = event.sessionIds ?? sessionIds;
		await this.#refresh();
	}

	/** 일정 화면에서 일정 삭제 (세부 일정 줄도 함께 지워진다) */
	async remove(event: ScheduleEvent) {
		await api.removeEvent(event.id);
		this.#forget(event);
		await this.#refresh();
	}

	/** 여러 일정을 한 번에 지운다 (같은 일정의 세부 일정 줄은 한 번만 지우면 된다) */
	async removeAll(events: ScheduleEvent[]) {
		const unique = [...new Map(events.map((e) => [e.id, e])).values()];
		await Promise.all(unique.map((e) => api.removeEvent(e.id)));
		unique.forEach((e) => this.#forget(e));
		await this.#refresh();
	}

	/** 지운 일정이 공지·활동의 '담음' 표시에 남지 않게 */
	#forget(event: ScheduleEvent) {
		if (event.activityId) {
			this.#savedActivities[event.activityId] = null;
			this.#savedSessions[event.activityId] = null;
		} else if (event.postId) this.#saved[event.postId] = null;
	}

	/**
	 * 이 일정과 연관된 다른 일정: 같은 공지에서 담은 다른 일정 (신청·발표·행사가 각각 일정이다).
	 * 같은 일정(id)의 세부 일정 줄은 이 일정의 일부라 세지 않는다. 받아 둔 달·다가오는 일정 안에서 찾는다
	 */
	relatedTo(event: ScheduleEvent): ScheduleEvent[] {
		const key = eventKey(event);
		const byKey: Record<string, ScheduleEvent> = {};
		for (const e of [...this.monthEvents, ...this.upcoming]) {
			if (e.kind !== 'mine' || eventKey(e) === key) continue;
			if (e.id === event.id) continue;
			// 세부 일정이 여러 줄인 일정도 하나로 (일정 id 기준)
			if (event.postId && e.postId === event.postId) byKey[e.id] = e;
		}
		return Object.values(byKey);
	}
}

export const schedule = new Schedule();
