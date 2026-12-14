import { i18n, t } from '#lib/i18n/index.svelte.ts';

/** 로컬 기준 YYYY-MM-DD */
export function toISODate(d: Date): string {
	const y = d.getFullYear();
	const m = String(d.getMonth() + 1).padStart(2, '0');
	const day = String(d.getDate()).padStart(2, '0');
	return `${y}-${m}-${day}`;
}

/** YYYY-MM-DD → 로컬 자정 Date */
export function parseISODate(s: string): Date {
	const [y, m, d] = s.slice(0, 10).split('-').map(Number);
	return new Date(y, m - 1, d);
}

export function addDays(d: Date, n: number): Date {
	const r = new Date(d);
	r.setDate(r.getDate() + n);
	return r;
}

export function startOfDay(d: Date = new Date()): Date {
	return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

/** 오늘 기준 남은 일수. 오늘 = 0, 지난 날 = 음수 */
export function daysUntil(date: string, today = startOfDay()): number {
	return Math.round((parseISODate(date).getTime() - today.getTime()) / 86_400_000);
}

/** 남은 일수 → D-Day / D-3 / D+2 */
export function ddayText(n: number): string {
	if (n === 0) return 'D-Day';
	return n > 0 ? `D-${n}` : `D+${-n}`;
}

export function ddayLabel(date: string): string {
	return ddayText(daysUntil(date));
}

const toDate = (date: string | Date) => (typeof date === 'string' ? parseISODate(date) : date);

/** 현재 언어의 요일 약칭 (일~토) */
export function weekdays(): string[] {
	return t('date.weekdays').split(',');
}

export function weekday(d: Date): string {
	return weekdays()[d.getDay()];
}

/** 영어 월 약칭 (Nov) */
export function monthShort(d: Date): string {
	return d.toLocaleDateString('en-US', { month: 'short' });
}

/** 11월 17일 (월) / Mon, Nov 17 */
export function formatDayLong(date: string | Date): string {
	const d = toDate(date);
	return t('date.long', {
		m: d.getMonth() + 1,
		mon: monthShort(d),
		d: d.getDate(),
		w: weekday(d)
	});
}

/** 2026-11-26 (목) / 2026-11-26 (Thu) — 연도까지 보여야 할 때 (공지 게시일) */
export function formatDateYmd(date: string | Date): string {
	const d = toDate(date);
	return `${toISODate(d)} (${weekday(d)})`;
}

/** 11.17 / 11/17 */
export function formatDayShort(date: string | Date): string {
	const d = toDate(date);
	return `${d.getMonth() + 1}${i18n.lang === 'en' ? '/' : '.'}${d.getDate()}`;
}

/** 방금 전 / 3시간 전 / 2일 전 / 11.3 */
export function formatRelative(iso: string, now = new Date()): string {
	const diff = (now.getTime() - new Date(iso).getTime()) / 1000;
	if (diff < 60) return t('date.justNow');
	if (diff < 3600) return t('date.minutesAgo', { n: Math.floor(diff / 60) });
	if (diff < 86_400) return t('date.hoursAgo', { n: Math.floor(diff / 3600) });
	if (diff < 86_400 * 7) return t('date.daysAgo', { n: Math.floor(diff / 86_400) });
	return formatDayShort(new Date(iso));
}

/** date 가 [start, end] 범위 안인지 (YYYY-MM-DD 문자열 비교) */
export function inRange(date: string, start: string, end?: string): boolean {
	return date >= start && date <= (end ?? start);
}
