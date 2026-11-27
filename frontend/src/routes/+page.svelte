<script lang="ts">
	import { asset, resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { CHANNEL_IDS } from '#lib/constants.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import NoticeItem from '#lib/components/NoticeItem.svelte';
	import Segmented from '#lib/components/Segmented.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import UpcomingList from '#lib/components/UpcomingList.svelte';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import type { Cafeteria, ChannelId, Notice, NoticeSort } from '#lib/types.ts';
	import { daysUntil, ddayLabel, formatDayLong, startOfDay, toISODate } from '#lib/utils/date.ts';

	let sort = $state<NoticeSort>('importance');
	let channel = $state<ChannelId | null>(null);
	let notices = $state<Notice[] | null>(null);
	let failed = $state(false);

	// 브리핑 카드는 필터와 무관하게 전체 공지 기준
	let all = $state<Notice[]>([]);
	let meals = $state<Cafeteria[] | null>(null);

	const today = toISODate(startOfDay());

	$effect(() => {
		const query = { sort, channel };
		let stale = false;
		notices = null;
		failed = false;
		api
			.getNotices(query)
			.then((list) => {
				if (stale) return;
				notices = list;
				if (!query.channel) all = list;
			})
			.catch(() => {
				if (!stale) failed = true;
			});
		return () => (stale = true);
	});

	$effect(() => {
		api
			.getMeals(today)
			.then((m) => (meals = m))
			.catch(() => (meals = []));
	});

	const postedToday = $derived(all.filter((n) => toISODate(new Date(n.postedAt)) === today).length);
	const closingSoon = $derived(
		all
			.filter((n) => n.deadline && daysUntil(n.deadline) >= 0 && daysUntil(n.deadline) <= 7)
			.toSorted((a, b) => a.deadline!.localeCompare(b.deadline!))
	);

	const todayMeal = $derived.by(() => {
		const hour = new Date().getHours();
		const time = hour < 14 ? 'lunch' : 'dinner';
		for (const c of meals ?? []) {
			const m = c.meals.find((x) => x.time === time) ?? c.meals[0];
			if (m) return { cafeteria: c, meal: m };
		}
		return null;
	});

	const greeting = $derived(
		session.user ? t('home.greetingUser', { name: session.user.nickname }) : t('home.greeting')
	);
</script>

<svelte:head>
	<title>Suriefing — {t('app.tagline')}</title>
</svelte:head>

<!-- 모바일 상단 바 -->
<header
	class="sticky top-0 z-30 border-b border-line bg-canvas/85 pt-safe backdrop-blur-xl md:hidden"
>
	<div class="flex h-14 items-center justify-between px-4">
		<a href={resolve('/')} class="flex items-center gap-2" aria-label={t('nav.homeLink')}>
			<img src={asset('logo.svg')} alt="" width="28" height="28" class="size-7" />
			<span class="text-[17px] font-bold tracking-tight">Suriefing</span>
		</a>
		{#if session.status === 'guest'}
			<a href={resolve('/login')} class="px-1 text-[14px] font-semibold text-fg-2"
				>{t('common.login')}</a
			>
		{/if}
	</div>
</header>

<div class="mx-auto w-full max-w-3xl px-4 md:px-8 xl:max-w-6xl">
	<div class="hidden pt-10 pb-7 md:block">
		<p class="text-[14px] font-medium text-fg-3 tabular">{formatDayLong(today)}</p>
		<h1 class="mt-1 text-[28px] font-bold tracking-tight">{greeting}</h1>
	</div>

	<div class="xl:grid xl:grid-cols-[minmax(0,1fr)_340px] xl:gap-10">
		<div class="min-w-0">
			<!-- 브리핑 카드 -->
			<section
				class="relative mt-4 overflow-hidden rounded-3xl bg-navy p-6 text-white md:mt-0 md:p-7"
				aria-label={t('home.summaryLabel')}
			>
				<span class="absolute top-6 right-6 size-2.5 rounded-full bg-cyan md:top-7 md:right-7"
				></span>
				<p class="text-[13px] font-medium text-white/60 tabular md:hidden">
					{formatDayLong(today)}
				</p>
				<p class="mt-1 text-[22px] leading-snug font-bold tracking-tight md:mt-0 md:text-[26px]">
					{t('home.newNotices', { n: postedToday })}<br class="sm:hidden" />
					{t('home.closingThisWeek', { n: closingSoon.length })}
				</p>
				{#if closingSoon[0]}
					<a
						href={resolve('/notices/[id]', { id: closingSoon[0].id })}
						class="mt-5 flex items-center gap-3 rounded-2xl bg-white/[0.07] px-4 py-3 transition-colors hover:bg-white/[0.11]"
					>
						<span class="shrink-0 text-[13px] font-semibold text-cyan tabular">
							{ddayLabel(closingSoon[0].deadline!)}
						</span>
						<span class="min-w-0 flex-1 truncate text-[14.5px] text-white/90"
							>{closingSoon[0].title}</span
						>
						<Icon name="chevron-right" size={18} class="text-white/40" />
					</a>
				{/if}
			</section>

			<!-- 다가오는 일정 (모바일·태블릿) -->
			{#if schedule.upcoming.length}
				<section class="mt-8 xl:hidden">
					<div class="mb-3 flex items-baseline justify-between">
						<h2 class="text-[17px] font-bold tracking-tight">{t('home.upcoming')}</h2>
						<a href={resolve('/schedule')} class="text-[13.5px] font-medium text-fg-3"
							>{t('common.all')}</a
						>
					</div>
					<UpcomingList events={schedule.upcoming} variant="scroll" limit={8} />
				</section>
			{/if}

			<!-- 공지 -->
			<section class="mt-8 md:mt-10" aria-labelledby="notice-heading">
				<div class="flex items-center justify-between">
					<h2 id="notice-heading" class="text-[17px] font-bold tracking-tight md:text-[19px]">
						{t('home.notices')}
					</h2>
					<Segmented
						label={t('home.sort')}
						bind:value={sort}
						options={[
							{ value: 'importance', label: t('home.sortImportance') },
							{ value: 'latest', label: t('home.sortLatest') },
							{ value: 'deadline', label: t('home.sortDeadline') }
						]}
					/>
				</div>

				<div
					class="-mx-4 mt-3 flex [scrollbar-width:none] gap-1.5 overflow-x-auto px-4 pb-1 md:mx-0 md:flex-wrap md:px-0"
					role="group"
					aria-label={t('home.channelFilter')}
				>
					{#each [null, ...CHANNEL_IDS] as id (id)}
						<button
							type="button"
							onclick={() => (channel = id)}
							aria-pressed={channel === id}
							class="h-8 shrink-0 rounded-full px-3.5 text-[13.5px] font-medium transition-colors
								{channel === id
								? 'bg-brand text-on-brand'
								: 'border border-line bg-surface text-fg-2 hover:border-line-strong'}"
						>
							{id ? t(`channel.${id}`) : t('common.all')}
						</button>
					{/each}
				</div>

				<div
					class="-mx-4 mt-4 divide-y divide-line border-y border-line bg-surface md:mx-0 md:overflow-hidden md:rounded-2xl md:border"
				>
					{#if failed}
						<p class="px-5 py-12 text-center text-[14px] text-fg-3">
							{t('home.loadFailed')}
						</p>
					{:else if notices === null}
						{#each { length: 5 }, i (i)}
							<div class="space-y-2.5 px-5 py-5">
								<Skeleton class="h-3 w-16" />
								<Skeleton class="h-4 w-4/5" />
								<Skeleton class="h-3.5 w-3/5" />
							</div>
						{/each}
					{:else if notices.length === 0}
						<p class="px-5 py-12 text-center text-[14px] text-fg-3">{t('home.empty')}</p>
					{:else}
						{#each notices as notice (notice.id)}
							<NoticeItem {notice} />
						{/each}
					{/if}
				</div>
				<p class="mt-3 px-1 pb-8 text-[12px] text-fg-3">
					{t('home.aiNotice')}
				</p>
			</section>
		</div>

		<!-- PC 우측 패널 -->
		<aside class="hidden xl:block">
			<div class="sticky top-10 space-y-5">
				<section class="rounded-2xl border border-line bg-surface p-5">
					<div class="flex items-baseline justify-between">
						<h2 class="text-[15px] font-bold">{t('home.upcoming')}</h2>
						<a href={resolve('/schedule')} class="text-[13px] font-medium text-fg-3 hover:text-fg-2"
							>{t('common.viewAll')}</a
						>
					</div>
					{#if schedule.upcoming.length}
						<div class="mt-2">
							<UpcomingList events={schedule.upcoming} limit={5} />
						</div>
					{:else}
						<p class="mt-4 text-[13.5px] text-fg-3">
							{t('home.upcomingEmpty')}
						</p>
					{/if}
				</section>

				<section class="rounded-2xl border border-line bg-surface p-5">
					<div class="flex items-baseline justify-between">
						<h2 class="text-[15px] font-bold">{t('home.todayMeal')}</h2>
						<a href={resolve('/meal')} class="text-[13px] font-medium text-fg-3 hover:text-fg-2"
							>{t('common.more')}</a
						>
					</div>
					{#if meals === null}
						<div class="mt-4 space-y-2">
							<Skeleton class="h-3.5 w-24" />
							<Skeleton class="h-3.5 w-full" />
						</div>
					{:else if todayMeal}
						<p class="mt-3 text-[13px] text-fg-3">
							{todayMeal.cafeteria.name} · {t(`meal.${todayMeal.meal.time}`)}
						</p>
						<p class="mt-1.5 text-[14px] leading-relaxed text-fg-2">
							{todayMeal.meal.items.join(', ')}
						</p>
					{:else}
						<p class="mt-3 text-[13.5px] text-fg-3">{t('home.noMealToday')}</p>
					{/if}
				</section>
			</div>
		</aside>
	</div>
</div>
