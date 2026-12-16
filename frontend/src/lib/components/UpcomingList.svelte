<script lang="ts">
	import { t } from '#lib/i18n/index.svelte.ts';
	import SessionLabel from '#lib/components/SessionLabel.svelte';
	import { rise, stagger } from '#lib/motion.ts';
	import { eventKey, type ScheduleEvent } from '#lib/types.ts';
	import { daysUntil, ddayLabel, formatDayShort } from '#lib/utils/date.ts';

	interface Props {
		events: ScheduleEvent[];
		limit?: number;
		/** 'list' 세로 목록 / 'scroll' 모바일 가로 스크롤 카드 */
		variant?: 'list' | 'scroll';
	}

	let { events, limit = 5, variant = 'list' }: Props = $props();

	const items = $derived(events.slice(0, limit));

	function meta(e: ScheduleEvent) {
		return e.kind === 'academic' ? t('schedule.academic') : t('schedule.myEvent');
	}
	/** 시작 전이면 D-n, 기간 일정이 진행 중이면 끝나는 날까지 D-n, 지난 하루 일정은 '진행 중' */
	function when(e: ScheduleEvent) {
		if (daysUntil(e.date) >= 0) return ddayLabel(e.date);
		if (e.endDate && daysUntil(e.endDate) >= 0)
			return t('schedule.untilEnd', { dday: ddayLabel(e.endDate) });
		return t('schedule.ongoing');
	}
</script>

{#if variant === 'scroll'}
	<!-- 화면 끝까지 스크롤되지만 처음엔 본문과 같은 여백(px-4)에서 시작. 스냅 기준(scroll-px-4)도 같은 여백을 줘야
		 첫 카드가 화면 왼쪽 끝으로 밀려 붙지 않는다 -->
	<ul
		class="-mx-4 flex snap-x scroll-px-4 [scrollbar-width:none] gap-2.5 overflow-x-auto px-4 pb-1"
	>
		{#each items as e, i (eventKey(e))}
			<li
				in:rise={{ delay: stagger(i, 40) }}
				class="w-[11.5rem] shrink-0 snap-start rounded-2xl border border-line bg-surface p-4"
			>
				<!-- 세부 일정 구분 이름은 제목이 두 줄로 잘려도 보이게 D-day 줄 오른쪽에 -->
				<p
					class="flex items-center justify-between gap-2 text-[13px] font-semibold text-fg tabular"
				>
					{when(e)}<SessionLabel label={e.sessionLabel} />
				</p>
				<p class="mt-1.5 line-clamp-2 min-h-[2.6em] text-[14px] leading-snug font-medium">
					{e.title}
				</p>
				<p class="mt-2 text-[12px] text-fg-3 tabular">{formatDayShort(e.date)} · {meta(e)}</p>
			</li>
		{/each}
	</ul>
{:else}
	<ul class="divide-y divide-line">
		{#each items as e, i (eventKey(e))}
			<li in:rise={{ delay: stagger(i, 40) }} class="flex items-center gap-3 py-3">
				<div class="w-11 shrink-0 text-center">
					<p class="text-[12px] text-fg-3 tabular">{formatDayShort(e.date)}</p>
				</div>
				<div class="min-w-0 flex-1">
					<p class="flex min-w-0 items-center gap-1.5">
						<span class="truncate text-[14px] font-medium">{e.title}</span>
						<SessionLabel label={e.sessionLabel} />
					</p>
					<p class="text-[12px] text-fg-3">{meta(e)}</p>
				</div>
				<span class="shrink-0 text-[12.5px] font-semibold text-fg-2 tabular">{when(e)}</span>
			</li>
		{/each}
	</ul>
{/if}
