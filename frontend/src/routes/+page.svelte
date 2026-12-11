<script lang="ts">
	import Seo from '#lib/components/Seo.svelte';
	import { asset, resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { t, channelName } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import NoticeItem from '#lib/components/NoticeItem.svelte';
	import NotifyPrompt from '#lib/components/NotifyPrompt.svelte';
	import Segmented from '#lib/components/Segmented.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import UpcomingList from '#lib/components/UpcomingList.svelte';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';
	import type { Channel, HomeData, Notice, NoticeSort } from '#lib/types.ts';
	import { ddayText, formatDayLong, startOfDay, toISODate } from '#lib/utils/date.ts';

	const PAGE_SIZE = 20;

	let sort = $state<NoticeSort>('importance');
	let channel = $state<string | null>(null);
	/** 검색창 입력값과, 입력이 멈춘 뒤(0.3초) 실제로 검색하는 값 */
	let query = $state('');
	let search = $state('');
	/** 세부 필터: 맞춤 공지만 / 중요(긴급·필수) 공지만 */
	let forMe = $state(false);
	let important = $state(false);
	let channels = $state<Channel[]>([]);
	let notices = $state<Notice[] | null>(null);
	let total = $state(0);
	let page = $state(1);
	let failed = $state(false);
	let loadingMore = $state(false);

	let home = $state<HomeData | null>(null);

	const today = toISODate(startOfDay());

	// 채널 칩은 한 번만 받는다
	$effect(() => {
		api
			.getChannels()
			.then((c) => (channels = c))
			.catch(() => {});
	});

	$effect(() => {
		const q = query.trim();
		const id = setTimeout(() => (search = q), 300);
		return () => clearTimeout(id);
	});

	// 정렬·채널·검색어·로그인 상태가 바뀌면 목록을 처음부터 다시 받는다 (개인화 결과가 달라진다)
	$effect(() => {
		if (session.status === 'loading') return;
		void session.user?.id;
		// 로그인이 풀리면 '맞춤만'은 쓸 수 없다
		const params = {
			sort,
			channel,
			q: search,
			important,
			forMe: forMe && session.authed,
			page: 1,
			size: PAGE_SIZE
		};
		let stale = false;
		notices = null;
		failed = false;
		page = 1;
		api
			.getNotices(params)
			.then((r) => {
				if (stale) return;
				notices = r.items;
				total = r.total;
			})
			.catch(() => {
				if (!stale) failed = true;
			});
		return () => (stale = true);
	});

	$effect(() => {
		if (session.status === 'loading') return;
		void session.user?.id;
		let stale = false;
		api
			.getHome()
			.then((h) => !stale && (home = h))
			.catch(() => {});
		return () => (stale = true);
	});

	function toggleForMe() {
		if (!session.authed) {
			toast.show(t('home.forMeNeedLogin'), { label: t('common.login'), href: resolve('/login') });
			return;
		}
		forMe = !forMe;
	}

	async function loadMore() {
		if (!notices || loadingMore) return;
		loadingMore = true;
		try {
			const r = await api.getNotices({
				sort,
				channel,
				q: search,
				important,
				forMe: forMe && session.authed,
				page: page + 1,
				size: PAGE_SIZE
			});
			const seen = new Set(notices.map((n) => n.id));
			notices = [...notices, ...r.items.filter((n) => !seen.has(n.id))];
			total = r.total;
			page += 1;
		} catch {
			/* 다음에 다시 누르면 된다 */
		} finally {
			loadingMore = false;
		}
	}

	/** 지금 시간대(점심 전이면 점심, 이후엔 저녁)에 맞는 식단 하나 */
	const todayMeal = $derived.by(() => {
		const time = new Date().getHours() < 14 ? 'lunch' : 'dinner';
		for (const c of home?.todayMeals ?? []) {
			const m = c.meals.find((x) => x.time === time) ?? c.meals[0];
			if (m) return { cafeteria: c, meal: m };
		}
		return null;
	});

	const greeting = $derived(
		session.user ? t('home.greetingUser', { name: session.user.nickname }) : t('home.greeting')
	);
</script>

<Seo title="Suriefing" />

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
			<!-- 브리핑 카드 — 누르면 읽지 않은 공지 목록 (비로그인은 새 공지 수를 보여주고, 목록에서 로그인 안내) -->
			<section
				class="relative mt-4 overflow-hidden rounded-3xl bg-navy text-white md:mt-0"
				aria-label={t('home.summaryLabel')}
			>
				<span
					class="pointer-events-none absolute top-6 right-6 size-2.5 rounded-full bg-cyan md:top-7 md:right-7"
				></span>
				<a
					href={resolve('/notices')}
					class="group block px-6 pt-6 transition-colors hover:bg-white/[0.03] md:px-7 md:pt-7 {home?.topDeadline
						? 'pb-1'
						: 'pb-6 md:pb-7'}"
				>
					<p class="text-[13px] font-medium text-white/60 tabular md:hidden">
						{formatDayLong(today)}
					</p>
					<p class="mt-1 text-[22px] leading-snug font-bold tracking-tight md:mt-0 md:text-[26px]">
						{#if home?.unreadCount != null}
							{t('home.unreadNotices', { n: home.unreadCount })}
						{:else}
							{t('home.newNotices', { n: home?.newCount ?? 0 })}
						{/if}<br class="sm:hidden" />
						{t('home.closingThisWeek', { n: home?.deadlineWeekCount ?? 0 })}
					</p>
					<span
						class="mt-2 inline-flex items-center gap-0.5 text-[13.5px] font-medium text-white/65 transition-colors group-hover:text-white"
					>
						{t('home.viewUnread')}
						<Icon name="chevron-right" size={16} />
					</span>
				</a>
				{#if home?.topDeadline}
					<a
						href={resolve('/notices/[id]', { id: home.topDeadline.postId })}
						class="mx-6 mt-4 mb-6 flex items-center gap-3 rounded-2xl bg-white/[0.07] px-4 py-3 transition-colors hover:bg-white/[0.11] md:mx-7 md:mb-7"
					>
						<span class="shrink-0 text-[13px] font-semibold text-cyan tabular">
							{ddayText(home.topDeadline.dDay)}
						</span>
						<span class="min-w-0 flex-1 truncate text-[14.5px] text-white/90"
							>{home.topDeadline.title}</span
						>
						<Icon name="chevron-right" size={18} class="text-white/40" />
					</a>
				{/if}
			</section>

			<!-- 알림이 꺼진 로그인 사용자에게 알림 켜기 안내 -->
			<NotifyPrompt />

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

				<!-- 공지 검색 (제목·요약·본문) -->
				<div class="relative mt-3" role="search">
					<Icon
						name="search"
						size={18}
						class="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-fg-3"
					/>
					<input
						type="search"
						bind:value={query}
						maxlength={100}
						placeholder={t('home.searchPlaceholder')}
						aria-label={t('home.search')}
						enterkeyhint="search"
						autocomplete="off"
						onkeydown={(e) => e.key === 'Enter' && (search = query.trim())}
						class="h-11 w-full rounded-xl border border-line bg-surface pr-11 pl-10 text-[15px] transition-colors placeholder:text-fg-3 focus:border-fg-3 focus:outline-none [&::-webkit-search-cancel-button]:appearance-none"
					/>
					{#if query}
						<button
							type="button"
							onclick={() => (query = search = '')}
							class="absolute top-1/2 right-1.5 flex size-8 -translate-y-1/2 items-center justify-center rounded-full text-fg-3 hover:bg-subtle hover:text-fg-2"
							aria-label={t('home.searchClear')}
						>
							<Icon name="x" size={16} />
						</button>
					{/if}
				</div>

				<div
					class="-mx-4 mt-3 flex [scrollbar-width:none] gap-1.5 overflow-x-auto px-4 pb-1 md:mx-0 md:flex-wrap md:px-0"
					role="group"
					aria-label={t('home.channelFilter')}
				>
					<button
						type="button"
						onclick={() => (channel = null)}
						aria-pressed={channel === null}
						class="h-8 shrink-0 rounded-full px-3.5 text-[13.5px] font-medium transition-colors
							{channel === null
							? 'bg-brand text-on-brand'
							: 'border border-line bg-surface text-fg-2 hover:border-line-strong'}"
					>
						{t('common.all')}
					</button>
					{#each channels as c (c.key)}
						<button
							type="button"
							onclick={() => (channel = c.key)}
							aria-pressed={channel === c.key}
							class="h-8 shrink-0 rounded-full px-3.5 text-[13.5px] font-medium transition-colors
								{channel === c.key
								? 'bg-brand text-on-brand'
								: 'border border-line bg-surface text-fg-2 hover:border-line-strong'}"
						>
							{channelName(c)}
						</button>
					{/each}
				</div>

				<!-- 세부 필터: 채널과 함께 걸린다 -->
				<div class="mt-2 flex gap-1.5" role="group" aria-label={t('home.detailFilter')}>
					{#snippet toggle(on: boolean, label: string, onclick: () => void)}
						<button
							type="button"
							{onclick}
							aria-pressed={on}
							class="flex h-7 items-center gap-1 rounded-lg px-2.5 text-[12.5px] font-medium transition-colors
								{on ? 'bg-accent-soft text-accent-ink' : 'text-fg-3 hover:bg-subtle hover:text-fg-2'}"
						>
							<Icon name={on ? 'check' : 'plus'} size={13} stroke={2.2} />
							{label}
						</button>
					{/snippet}
					{@render toggle(forMe && session.authed, t('home.onlyForMe'), toggleForMe)}
					{@render toggle(important, t('home.onlyImportant'), () => (important = !important))}
				</div>

				<div
					class="-mx-4 mt-4 divide-y divide-line border-y border-line bg-surface md:mx-0 md:overflow-hidden md:rounded-2xl md:border"
				>
					{#if failed}
						<p class="px-5 py-12 text-center text-[14px] text-fg-3">{t('home.loadFailed')}</p>
					{:else if notices === null}
						{#each { length: 5 }, i (i)}
							<div class="space-y-2.5 px-5 py-5">
								<Skeleton class="h-3 w-16" />
								<Skeleton class="h-4 w-4/5" />
								<Skeleton class="h-3.5 w-3/5" />
							</div>
						{/each}
					{:else if notices.length === 0}
						<p class="px-5 py-12 text-center text-[14px] text-fg-3">
							{search
								? t('home.searchEmpty', { q: search })
								: forMe || important
									? t('home.filterEmpty')
									: t('home.empty')}
						</p>
					{:else}
						{#each notices as notice, i (notice.id)}
							<!-- 더 보기로 추가된 항목도 처음부터 다시 세지 않게 페이지 안 순서로 지연 -->
							<NoticeItem {notice} index={i % PAGE_SIZE} />
						{/each}
					{/if}
				</div>

				{#if notices && notices.length < total}
					<button
						type="button"
						onclick={loadMore}
						disabled={loadingMore}
						class="mt-4 h-11 w-full rounded-xl border border-line bg-surface text-[14px] font-medium text-fg-2 hover:text-fg disabled:opacity-60"
					>
						{t('home.loadMore')}
						<span class="text-fg-3 tabular">({notices.length}/{total})</span>
					</button>
				{/if}
				<p class="mt-3 px-1 pb-8 text-[12px] text-fg-3">{t('home.aiNotice')}</p>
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
						<p class="mt-4 text-[13.5px] text-fg-3">{t('home.upcomingEmpty')}</p>
					{/if}
				</section>

				<section class="rounded-2xl border border-line bg-surface p-5">
					<div class="flex items-baseline justify-between">
						<h2 class="text-[15px] font-bold">{t('home.todayMeal')}</h2>
						<a href={resolve('/meal')} class="text-[13px] font-medium text-fg-3 hover:text-fg-2"
							>{t('common.more')}</a
						>
					</div>
					{#if home === null}
						<div class="mt-4 space-y-2">
							<Skeleton class="h-3.5 w-24" />
							<Skeleton class="h-3.5 w-full" />
						</div>
					{:else if todayMeal}
						<p class="mt-3 text-[13px] text-fg-3">
							{todayMeal.cafeteria.name} · {t(
								`meal.${todayMeal.meal.time}`
							)}{#if todayMeal.meal.corner}
								· {todayMeal.meal.corner}{/if}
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
