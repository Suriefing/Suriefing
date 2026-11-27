import { api } from '#lib/api/index.ts';
import type { Notice, ScheduleEvent } from '#lib/types.ts';
import { startOfDay, toISODate } from '#lib/utils/date.ts';

class Schedule {
	events = $state<ScheduleEvent[]>([]);
	loaded = $state(false);
	#loading: Promise<void> | null = null;

	load(force = false) {
		if (this.loaded && !force) return Promise.resolve();
		this.#loading ??= api
			.getEvents()
			.then((events) => {
				this.events = events;
				this.loaded = true;
			})
			.catch(() => {
				this.events = [];
			})
			.finally(() => {
				this.#loading = null;
			});
		return this.#loading;
	}

	reset() {
		this.events = [];
		this.loaded = false;
	}

	/** 오늘 이후(진행 중 포함) 일정, 가까운 순 */
	get upcoming() {
		const today = toISODate(startOfDay());
		return this.events
			.filter((e) => (e.endDate ?? e.date) >= today)
			.toSorted((a, b) => a.date.localeCompare(b.date));
	}

	eventForNotice(noticeId: string) {
		return this.events.find((e) => e.noticeId === noticeId);
	}

	async addNotice(notice: Notice) {
		if (this.eventForNotice(notice.id)) return;
		const created = await api.addEvent({
			title: notice.title,
			date: notice.deadline ?? toISODate(new Date(notice.postedAt)),
			source: 'notice',
			noticeId: notice.id,
			channel: notice.channel
		});
		this.events = [...this.events, created];
	}

	async remove(id: string) {
		const prev = this.events;
		this.events = prev.filter((e) => e.id !== id);
		try {
			await api.removeEvent(id);
		} catch (e) {
			this.events = prev;
			throw e;
		}
	}

	async toggleNotice(notice: Notice) {
		const existing = this.eventForNotice(notice.id);
		if (existing) await this.remove(existing.id);
		else await this.addNotice(notice);
		return !existing;
	}
}

export const schedule = new Schedule();
