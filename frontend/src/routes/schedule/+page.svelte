<script lang="ts">
	import Seo from '#lib/components/Seo.svelte';
	import { resolve } from '$app/paths';
	import { t } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import UpcomingList from '#lib/components/UpcomingList.svelte';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';
	import { eventKey, type ScheduleEvent } from '#lib/types.ts';
	import { chunk, layoutWeek } from '#lib/utils/calendar.ts';
	import { swipe } from '#lib/actions/swipe.ts';
	import DeleteEventDialog from '#lib/components/DeleteEventDialog.svelte';
	import SessionLabel from '#lib/components/SessionLabel.svelte';
	import { rise, stagger } from '#lib/motion.ts';
	import {
		addDays,
		formatDayLong,
		formatDayShort,
		monthShort,
		weekdays,
		inRange,
		startOfDay,
		toISODate
	} from '#lib/utils/date.ts';

	const today = toISODate(startOfDay());

	let cursor = $state(new Date(new Date().getFullYear(), new Date().getMonth(), 1));
	let selected = $state(today);

	/** 달력 칸: 앞뒤 달 날짜까지 채운 6주 이하 */
	const days = $derived.by(() => {
		const first = cursor;
		const start = addDays(first, -first.getDay());
		const last = new Date(first.getFullYear(), first.getMonth() + 1, 0);
		const weeks = Math.ceil((first.getDay() + last.getDate()) / 7);
		return Array.from({ length: weeks * 7 }, (_, i) => {
			const d = addDays(start, i);
			return {
				iso: toISODate(d),
				date: d.getDate(),
				inMonth: d.getMonth() === first.getMonth(),
				dow: d.getDay()
			};
		});
	});

	/** 한 칸에 겹쳐 보여줄 최대 줄 수. 넘치는 일정은 '+n' 으로 줄이고 아래 목록에서 본다 */
	const MAX_LANES = 3;

	/** 주마다 일정 막대 배치 — 기간 일정은 한 막대로 이어 그린다 */
	const weeks = $derived(
		chunk(days, 7).map((week) => ({
			days: week,
			layout: layoutWeek(
				week.map((d) => d.iso),
				schedule.monthEvents,
				MAX_LANES
			)
		}))
	);

	// 보이는 달과 앞뒤 달 일정을 받아 둔다 (로그인 상태가 바뀌면 스토어가 비워지므로 다시 받는다)
	$effect(() => {
		void session.status;
		void schedule.loaded;
		schedule.loadAround(cursor.getFullYear(), cursor.getMonth() + 1);
	});

	const eventsOn = (iso: string) =>
		schedule.monthEvents.filter((e) => inRange(iso, e.date, e.endDate));
	const selectedEvents = $derived(eventsOn(selected));

	function move(n: number) {
		cursor = new Date(cursor.getFullYear(), cursor.getMonth() + n, 1);
	}
	function goToday() {
		const now = new Date();
		cursor = new Date(now.getFullYear(), now.getMonth(), 1);
		selected = today;
	}

	/** 종류 · 기간 · 시간 · 장소 (있는 것만) */
	function detail(e: ScheduleEvent) {
		return [
			label(e),
			e.endDate ? `${formatDayShort(e.date)} – ${formatDayShort(e.endDate)}` : null,
			// 시각: 09:00–18:00 / 마감 시각만 있으면 ~18:00
			e.startTime
				? `${e.startTime}${e.endTime ? `–${e.endTime}` : ''}`
				: e.endTime
					? `~${e.endTime}`
					: null,
			// 세부 일정(건물별 단수 등)은 공지에 적힌 장소 대신 본교 전체·연결된 건물
			e.campusWide
				? t('notice.campusWide')
				: e.buildings?.length
					? e.buildings.map((b) => b.name).join(', ')
					: e.location
		]
			.filter(Boolean)
			.join(' · ');
	}

	function label(e: ScheduleEvent) {
		if (e.kind === 'academic') return t('schedule.academic');
		return t('schedule.myEvent');
	}

	/* ── 일정 삭제: 확인창에서 '이 일정만' / '연관된 일정 모두' 를 고른다 ── */
	let deleting = $state<ScheduleEvent | null>(null);
	let deleteBusy = $state(false);
	const related = $derived(deleting ? schedule.relatedTo(deleting) : []);

	async function confirmDelete(all: boolean) {
		const e = deleting;
		if (!e) return;
		deleteBusy = true;
		try {
			if (all) await schedule.removeAll([e, ...related]);
			else await schedule.remove(e);
			toast.show(t('toast.scheduleRemoved'));
			deleting = null;
		} catch {
			toast.show(t('common.retryLater'));
		} finally {
			deleteBusy = false;
		}
	}
</script>

<Seo title={`${t('schedule.title')} | Suriefing`} />

<div class="mx-auto w-full max-w-3xl md:px-8 xl:max-w-6xl">
	<PageHeader title={t('schedule.title')} description={t('schedule.description')} />

	<div class="px-4 pb-10 md:px-0 xl:grid xl:grid-cols-[minmax(0,1fr)_340px] xl:gap-8">
		<!-- 달력 -->
		<!-- 좌우로 밀면 다음·이전 달 -->
		<section
			use:swipe={{ onleft: () => move(1), onright: () => move(-1) }}
			class="mt-4 rounded-2xl border border-line bg-surface p-4 md:mt-0 md:p-5"
		>
			<div class="flex items-center justify-between">
				<h2 class="text-[17px] font-bold tabular">
					{t('schedule.month', {
						y: cursor.getFullYear(),
						m: cursor.getMonth() + 1,
						mon: monthShort(cursor)
					})}
				</h2>
				<div class="flex items-center gap-1">
					<button
						type="button"
						onclick={goToday}
						class="mr-1 h-8 rounded-full border border-line px-3 text-[13px] font-medium text-fg-2 hover:bg-subtle"
						>{t('schedule.today')}</button
					>
					<button
						type="button"
						onclick={() => move(-1)}
						class="flex size-8 items-center justify-center rounded-full text-fg-2 hover:bg-subtle"
						aria-label={t('schedule.prevMonth')}><Icon name="chevron-left" /></button
					>
					<button
						type="button"
						onclick={() => move(1)}
						class="flex size-8 items-center justify-center rounded-full text-fg-2 hover:bg-subtle"
						aria-label={t('schedule.nextMonth')}><Icon name="chevron-right" /></button
					>
				</div>
			</div>

			<div
				class="mt-4 grid grid-cols-7 gap-x-0.5 text-center text-[12px] font-medium text-fg-3 md:gap-x-1"
			>
				{#each weekdays() as w (w)}<div class="pb-2">{w}</div>{/each}
			</div>
			<div class="space-y-0.5">
				{#each weeks as w (w.days[0].iso)}
					<!-- 한 주: 날짜 칸(버튼) 위에 일정 막대 레이어를 겹쳐 그린다. 막대는 클릭을 아래 날짜 칸으로 넘긴다 -->
					<div
						class="week relative grid grid-cols-7 gap-x-0.5 md:gap-x-1"
						style="--lanes: {w.layout.lanes}"
					>
						{#each w.days as d, i (d.iso)}
							{@const isSel = d.iso === selected}
							<button
								type="button"
								onclick={() => (selected = d.iso)}
								aria-pressed={isSel}
								aria-label={t('schedule.dayLabel', {
									date: formatDayLong(d.iso),
									n: eventsOn(d.iso).length
								})}
								class="flex flex-col items-center rounded-lg px-0.5 pt-1 pb-0.5 transition-colors hover:bg-subtle/60
									{d.inMonth ? '' : 'opacity-35'}"
							>
								<!-- 오늘: 남색 원 / 고른 날: 옅은 하늘색 원 (칸 전체를 칠하지 않는다) -->
								<span
									class="flex size-7 items-center justify-center rounded-full text-[14px] tabular transition-colors
										{d.iso === today
										? 'bg-brand font-semibold text-on-brand'
										: isSel
											? 'bg-accent-soft font-semibold text-accent-ink'
											: d.dow === 0
												? 'text-fg-3'
												: ''}
										{isSel && d.iso === today ? 'ring-2 ring-accent/40 ring-offset-1 ring-offset-surface' : ''}"
								>
									{d.date}
								</span>
								{#if w.layout.hidden[i] > 0}
									<span class="mt-auto text-[10.5px] text-fg-3 tabular">+{w.layout.hidden[i]}</span>
								{/if}
							</button>
						{/each}

						<div
							class="pointer-events-none absolute inset-x-0 top-8 grid auto-rows-[4px] grid-cols-7 gap-x-0.5 gap-y-[3px] md:auto-rows-[18px] md:gap-x-1 md:gap-y-[2px]"
							aria-hidden="true"
						>
							{#each w.layout.bars as b (eventKey(b.event) + ':' + b.col)}
								<div
									style="grid-column: {b.col + 1} / span {b.span}; grid-row: {b.lane + 1}"
									class="min-w-0 overflow-hidden
										{b.event.kind === 'academic'
										? 'bg-line-strong md:bg-subtle md:text-fg-2'
										: 'bg-accent md:bg-accent-soft md:text-accent-ink'}
										{b.startsHere ? 'rounded-l-full md:rounded-l-md' : ''}
										{b.endsHere ? 'rounded-r-full md:rounded-r-md' : ''}"
								>
									<!-- 모바일은 가는 선, 태블릿·PC는 제목이 있는 막대 -->
									<span class="hidden truncate px-1.5 text-[11px] leading-[18px] md:block"
										>{b.event.title}</span
									>
								</div>
							{/each}
						</div>
					</div>
				{/each}
			</div>

			<div class="mt-4 flex gap-4 border-t border-line pt-3 text-[12px] text-fg-3">
				<span class="flex items-center gap-1.5"
					><span class="size-1.5 rounded-full bg-accent"></span>{t('schedule.mine')}</span
				>
				<span class="flex items-center gap-1.5"
					><span class="size-1.5 rounded-full bg-line-strong"></span>{t('schedule.academic')}</span
				>
			</div>
		</section>

		<div class="mt-6 space-y-6 xl:mt-0">
			<!-- 선택한 날 -->
			<section>
				<h2 class="text-[15px] font-bold tabular">{formatDayLong(selected)}</h2>
				{#if selectedEvents.length}
					<ul class="mt-3 space-y-2">
						{#each selectedEvents as e, i (eventKey(e))}
							<li
								in:rise={{ delay: stagger(i, 40) }}
								class="flex items-center gap-3 rounded-2xl border border-line bg-surface px-4 py-3.5"
							>
								<span
									class="h-9 w-1 shrink-0 rounded-full {e.kind === 'academic'
										? 'bg-line-strong'
										: 'bg-accent'}"
								></span>
								<div class="min-w-0 flex-1">
									<p class="flex min-w-0 items-center gap-1.5">
										{#if e.postId}
											<a
												href={resolve('/notices/[id]', { id: e.postId })}
												class="truncate text-[14.5px] font-semibold hover:underline">{e.title}</a
											>
										{:else}
											<span class="truncate text-[14.5px] font-semibold">{e.title}</span>
										{/if}
										<SessionLabel label={e.sessionLabel} />
									</p>
									<p class="mt-0.5 text-[12.5px] text-fg-3 tabular">
										{detail(e)}
									</p>
								</div>
								{#if e.kind !== 'academic'}
									<button
										type="button"
										onclick={() => (deleting = e)}
										class="flex size-8 shrink-0 items-center justify-center rounded-full text-fg-3 hover:bg-subtle hover:text-fg"
										aria-label={t('schedule.delete')}
									>
										<Icon name="x" size={16} />
									</button>
								{/if}
							</li>
						{/each}
					</ul>
				{:else}
					<p
						class="mt-3 rounded-2xl border border-dashed border-line px-4 py-6 text-center text-[13.5px] text-fg-3"
					>
						{t('schedule.none')}
					</p>
				{/if}
			</section>

			<section>
				<h2 class="text-[15px] font-bold">{t('schedule.upcoming')}</h2>
				{#if schedule.upcoming.length}
					<div class="mt-1"><UpcomingList events={schedule.upcoming} limit={6} /></div>
				{:else if schedule.loaded}
					<p class="mt-3 text-[13.5px] text-fg-3">{t('schedule.upcomingNone')}</p>
				{/if}
			</section>

			{#if session.status === 'guest'}
				<a
					href={resolve('/login')}
					class="flex items-center justify-between rounded-2xl bg-subtle px-4 py-3.5 text-[13.5px] text-fg-2 hover:text-fg"
				>
					{t('schedule.guestCta')}
					<Icon name="chevron-right" size={18} />
				</a>
			{/if}
		</div>
	</div>
</div>

<DeleteEventDialog
	event={deleting}
	{related}
	busy={deleteBusy}
	ononly={() => confirmDelete(false)}
	onall={() => confirmDelete(true)}
	onclose={() => (deleting = null)}
/>

<style>
	/* 한 주의 높이: 날짜 숫자 영역(2rem) + 막대 줄 수만큼 (막대 높이: 모바일 4px+3px, md 이상 18px+2px) */
	.week {
		min-height: calc(2rem + var(--lanes) * 7px + 0.6rem);
	}
	@media (min-width: 768px) {
		.week {
			min-height: max(3.25rem, calc(2rem + var(--lanes) * 20px + 0.9rem));
		}
	}
</style>
