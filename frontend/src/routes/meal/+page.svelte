<script lang="ts">
	import Seo from '#lib/components/Seo.svelte';
	import { api } from '#lib/api/index.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import { swipe } from '#lib/actions/swipe.ts';
	import { rise } from '#lib/motion.ts';
	import type { MealDay } from '#lib/types.ts';
	import {
		addDays,
		formatDayShort,
		parseISODate,
		startOfDay,
		toISODate,
		weekday
	} from '#lib/utils/date.ts';

	// 식당은 주말에 운영하지 않으므로 월~금만 보여준다. 주말에 열면 다음 주 월요일부터 보여준다
	const todayDate = startOfDay();
	const today = toISODate(todayDate);
	const isWeekend = todayDate.getDay() === 0 || todayDate.getDay() === 6;
	let weekOffset = $state(isWeekend ? 1 : 0);
	let selected = $state(
		isWeekend ? toISODate(addDays(todayDate, (8 - todayDate.getDay()) % 7)) : today
	);
	let days = $state<MealDay[] | null>(null);
	let failed = $state(false);

	/** 이번 주 월~금 */
	const week = $derived.by(() => {
		const base = addDays(startOfDay(), weekOffset * 7);
		const monday = addDays(base, -((base.getDay() + 6) % 7));
		return Array.from({ length: 5 }, (_, i) => toISODate(addDays(monday, i)));
	});

	const weekLabel = $derived.by(() => {
		const d = parseISODate(week[0]);
		return t('meal.week', {
			m: d.getMonth() + 1,
			w: Math.ceil(d.getDate() / 7),
			date: formatDayShort(d)
		});
	});

	// 주(월~금)가 바뀔 때만 그 주 식단을 받는다. 날짜 탭은 받아 둔 주에서 고른다
	$effect(() => {
		const weekStart = week[0];
		let stale = false;
		days = null;
		failed = false;
		api
			.getMealWeek(weekStart)
			.then((d) => !stale && (days = d))
			.catch(() => !stale && (failed = true));
		return () => (stale = true);
	});

	const cafeterias = $derived(
		days ? (days.find((d) => d.date === selected)?.cafeterias ?? []) : null
	);

	function shiftWeek(n: number) {
		weekOffset += n;
		selected = weekOffset === 0 && !isWeekend ? today : week[0];
	}

	/** 다음·이전 날 (월~금, 주를 넘어가면 그 주를 받는다) — 메뉴 영역을 좌우로 밀 때 */
	function moveDay(n: 1 | -1) {
		const i = week.indexOf(selected) + n;
		if (i >= 0 && i < week.length) {
			selected = week[i];
			return;
		}
		weekOffset += n;
		const base = addDays(startOfDay(), weekOffset * 7);
		const monday = addDays(base, -((base.getDay() + 6) % 7));
		selected = toISODate(addDays(monday, n > 0 ? 0 : 4));
	}

	const won = (n: number) => t('meal.price', { n: n.toLocaleString('ko-KR') });
</script>

<Seo title={`${t('meal.title')} | Suriefing`} />

<div class="mx-auto w-full max-w-3xl md:px-8 xl:max-w-6xl">
	<PageHeader title={t('meal.title')} description={t('meal.description')} />

	<div class="px-4 md:px-0">
		<!-- 주간 날짜 선택 -->
		<div class="mt-4 flex items-center justify-between md:mt-0">
			<p class="text-[15px] font-semibold">{weekLabel}</p>
			<div class="flex gap-1">
				<button
					type="button"
					onclick={() => shiftWeek(-1)}
					class="flex size-9 items-center justify-center rounded-full text-fg-2 hover:bg-subtle"
					aria-label={t('meal.prevWeek')}
				>
					<Icon name="chevron-left" />
				</button>
				<button
					type="button"
					onclick={() => shiftWeek(1)}
					class="flex size-9 items-center justify-center rounded-full text-fg-2 hover:bg-subtle"
					aria-label={t('meal.nextWeek')}
				>
					<Icon name="chevron-right" />
				</button>
			</div>
		</div>

		<div
			class="mt-3 grid grid-cols-5 gap-1 rounded-2xl border border-line bg-surface p-1.5 xl:max-w-lg"
		>
			{#each week as date (date)}
				{@const d = parseISODate(date)}
				{@const active = date === selected}
				<button
					type="button"
					onclick={() => (selected = date)}
					aria-pressed={active}
					class="flex flex-col items-center gap-0.5 rounded-xl py-2 transition-colors
						{active ? 'bg-brand text-on-brand' : 'hover:bg-subtle'}"
				>
					<span class="text-[11.5px] {active ? 'text-on-brand/70' : 'text-fg-2'}">{weekday(d)}</span
					>
					<span class="text-[15px] font-semibold tabular">{d.getDate()}</span>
					<span
						class="size-1 rounded-full {date === today && !active ? 'bg-accent' : 'bg-transparent'}"
					></span>
				</button>
			{/each}
		</div>

		<!-- 식당별 메뉴 -->
		<!-- 좌우로 밀면 다음·이전 날 -->
		<div
			use:swipe={{ onleft: () => moveDay(1), onright: () => moveDay(-1) }}
			class="mt-6 grid gap-4 pb-10 md:grid-cols-2"
		>
			{#if failed}
				<p class="col-span-full py-16 text-center text-[14px] text-fg-3">
					{t('meal.loadFailed')}
				</p>
			{:else if cafeterias === null}
				{#each { length: 2 }, i (i)}
					<div class="space-y-3 rounded-2xl border border-line bg-surface p-5">
						<Skeleton class="h-4 w-24" />
						<Skeleton class="h-3 w-32" />
						<Skeleton class="mt-4 h-20 w-full" />
					</div>
				{/each}
			{:else}
				<!-- 날을 바꾸면 카드를 새로 그려(key 에 날짜) 두 식당이 같은 시점에 함께 올라온다 -->
				{#each cafeterias as c (selected + c.id)}
					<section in:rise class="rounded-2xl border border-line bg-surface">
						<header class="border-b border-line px-5 py-4">
							<h2 class="text-[16px] font-bold">{c.name}</h2>
							<p class="mt-0.5 text-[13px] text-fg-3">{c.location}</p>
							<!-- 운영 시간 변경 등 안내 (식단은 있음) -->
							{#if c.notice}
								<p class="mt-2 text-[12.5px] leading-relaxed text-accent-ink">{c.notice}</p>
							{/if}
						</header>
						{#if c.meals.length === 0}
							<!-- 식단이 없으면 서버 안내(방학 중 미운영 등), 없으면 기본 문구 -->
							<p class="px-5 py-8 text-center text-[14px] text-fg-3">
								{c.message ?? t('meal.closed')}
							</p>
						{:else}
							<div class="divide-y divide-line">
								{#each c.meals as m, i (i)}
									<div class="px-5 py-4">
										<div class="flex items-baseline justify-between gap-2">
											<h3 class="text-[14px] font-semibold">
												{t(`meal.${m.time}`)}{#if m.corner}<span
														class="ml-1.5 font-medium text-fg-3">{m.corner}</span
													>{/if}
											</h3>
											<p class="text-[12.5px] text-fg-3 tabular">
												{m.hours ?? ''}{#if m.price}{#if m.hours}<span class="mx-1.5">·</span
														>{/if}{won(m.price)}{/if}
											</p>
										</div>
										<ul class="mt-2 space-y-0.5">
											{#each m.items as item, k (k)}
												<li class="text-[14.5px] leading-relaxed text-fg-2">{item}</li>
											{/each}
										</ul>
									</div>
								{/each}
							</div>
						{/if}
					</section>
				{/each}
			{/if}
		</div>
	</div>
</div>
