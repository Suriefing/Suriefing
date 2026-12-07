<script lang="ts">
	import { resolve } from '$app/paths';
	import { t } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import UpcomingList from '#lib/components/UpcomingList.svelte';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';
	import type { ScheduleEvent } from '#lib/types.ts';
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

	function label(e: ScheduleEvent) {
		return e.kind === 'academic' ? t('schedule.academic') : t('schedule.myEvent');
	}

	async function remove(e: ScheduleEvent) {
		try {
			await schedule.remove(e);
			toast.show(t('toast.scheduleRemoved'));
		} catch {
			toast.show(t('common.retryLater'));
		}
	}
</script>

<svelte:head>
	<title>{t('schedule.title')} — Suriefing</title>
</svelte:head>

<div class="mx-auto w-full max-w-3xl md:px-8 xl:max-w-6xl">
	<PageHeader title={t('schedule.title')} description={t('schedule.description')} />

	<div class="px-4 pb-10 md:px-0 xl:grid xl:grid-cols-[minmax(0,1fr)_340px] xl:gap-8">
		<!-- 달력 -->
		<section class="mt-4 rounded-2xl border border-line bg-surface p-4 md:mt-0 md:p-5">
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

			<div class="mt-4 grid grid-cols-7 text-center text-[12px] font-medium text-fg-3">
				{#each weekdays() as w (w)}<div class="pb-2">{w}</div>{/each}
			</div>
			<div class="grid grid-cols-7 gap-y-1">
				{#each days as d (d.iso)}
					{@const evs = eventsOn(d.iso)}
					{@const isSel = d.iso === selected}
					<button
						type="button"
						onclick={() => (selected = d.iso)}
						aria-pressed={isSel}
						aria-label={t('schedule.dayLabel', { date: formatDayLong(d.iso), n: evs.length })}
						class="flex min-h-14 flex-col items-center rounded-xl px-0.5 pt-1.5 pb-1 transition-colors md:min-h-20 xl:min-h-24 xl:items-stretch xl:px-1.5
							{isSel ? 'bg-brand-soft' : 'hover:bg-subtle'}
							{d.inMonth ? '' : 'opacity-35'}"
					>
						<span
							class="flex size-7 items-center justify-center self-center rounded-full text-[14px] tabular xl:self-start
								{d.iso === today ? 'bg-brand font-semibold text-on-brand' : d.dow === 0 ? 'text-fg-3' : ''}"
						>
							{d.date}
						</span>
						<!-- 모바일·태블릿: 점 / PC: 제목 -->
						<span class="mt-1 flex gap-0.5 xl:hidden">
							{#each evs.slice(0, 3) as e (e.id)}
								<span
									class="size-1.5 rounded-full {e.kind === 'academic'
										? 'bg-line-strong'
										: 'bg-accent'}"
								></span>
							{/each}
						</span>
						<span class="mt-1 hidden w-full space-y-0.5 xl:block">
							{#each evs.slice(0, 2) as e (e.id)}
								<span
									class="block truncate rounded px-1 py-px text-left text-[11.5px]
										{e.kind === 'academic' ? 'bg-subtle text-fg-2' : 'bg-accent-soft text-accent-ink'}">{e.title}</span
								>
							{/each}
							{#if evs.length > 2}
								<span class="block px-1 text-left text-[11px] text-fg-3">+{evs.length - 2}</span>
							{/if}
						</span>
					</button>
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
						{#each selectedEvents as e (e.id)}
							<li
								class="flex items-center gap-3 rounded-2xl border border-line bg-surface px-4 py-3.5"
							>
								<span
									class="h-9 w-1 shrink-0 rounded-full {e.kind === 'academic'
										? 'bg-line-strong'
										: 'bg-accent'}"
								></span>
								<div class="min-w-0 flex-1">
									{#if e.postId}
										<a
											href={resolve('/notices/[id]', { id: e.postId })}
											class="block truncate text-[14.5px] font-semibold hover:underline"
											>{e.title}</a
										>
									{:else}
										<p class="truncate text-[14.5px] font-semibold">{e.title}</p>
									{/if}
									<p class="mt-0.5 text-[12.5px] text-fg-3 tabular">
										{label(e)}{#if e.endDate}
											· {formatDayShort(e.date)} – {formatDayShort(e.endDate)}{/if}
									</p>
								</div>
								{#if e.kind !== 'academic'}
									<button
										type="button"
										onclick={() => remove(e)}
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
