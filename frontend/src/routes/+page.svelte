<script lang="ts">
	import { tick, untrack } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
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
	import { homeState } from '#lib/stores/home.svelte.ts';
	import { bookmarks } from '#lib/stores/bookmarks.svelte.ts';
	import { appear, reveal } from '#lib/motion.ts';
	import type { Affiliation, Channel, HomeData } from '#lib/types.ts';
	import { formatDayLong, startOfDay, toISODate } from '#lib/utils/date.ts';

	const PAGE_SIZE = 20;

	// 정렬·채널·검색어·세부 필터·불러온 목록은 homeState(페이지 밖)에 둔다 → 공지를 보고 돌아와도 그대로
	const hs = homeState;
	let channels = $state<Channel[]>([]);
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
		const q = hs.query.trim();
		const id = setTimeout(() => (hs.search = q), 300);
		return () => clearTimeout(id);
	});

	/** 지금 목록 조건 (로그인이 풀리면 '맞춤만'·'읽지 않은 공지만'은 쓸 수 없다) */
	const params = $derived({
		sort: hs.sort,
		channel: hs.channel,
		q: hs.search,
		important: hs.important,
		forMe: hs.forMe && session.authed,
		unread: hs.unread && session.authed,
		bookmarked: hs.bookmarked && session.authed,
		affiliations: hs.audience,
		// 학년은 재학생을 골랐을 때만
		grades: hs.audience.includes('undergrad') ? hs.grades : []
	});
	/** 조건이 같고 같은 사용자일 때만 받아 둔 목록을 다시 쓴다 (개인화 결과가 사용자마다 다르다) */
	const listKey = $derived(`${session.user?.id ?? ''}|${JSON.stringify(params)}`);
	const current = $derived(hs.list?.key === listKey ? hs.list : null);
	/** '읽지 않은 공지만'이면 보고 돌아온 공지(이제 읽음)를, '저장한 공지만'이면 별표를 푼 공지를 목록에서 뺀다 */
	const notices = $derived(
		current
			? current.items.filter(
					(n) =>
						!(params.unread && n.read === true) &&
						!(params.bookmarked && !bookmarks.isBookmarked(n))
				)
			: null
	);
	/** 세부 필터·대상자 필터가 하나라도 켜져 있으면 (빈 목록 문구용) */
	/** 접힌 영역의 필터 중 켜진 개수 — 접혀 있어도 모르고 지나치지 않게 아이콘에 표시 */
	const hiddenFilterCount = $derived(
		(hs.bookmarked && session.authed ? 1 : 0) + hs.audience.length
	);

	const anyFilter = $derived(
		hs.forMe || hs.important || hs.unread || hs.bookmarked || hs.audience.length > 0
	);
	const total = $derived(current?.total ?? 0);

	// 조건이 바뀌면 목록을 처음부터 다시 받는다. 돌아왔을 때 같은 조건의 새 목록이 있으면 그대로 쓴다
	$effect(() => {
		if (session.status === 'loading') return;
		const key = listKey;
		const query = params;
		if (untrack(() => hs.isFresh(key))) return;
		let stale = false;
		failed = false;
		api
			.getNotices({ ...query, page: 1, size: PAGE_SIZE })
			.then((r) => {
				if (stale) return;
				hs.list = { key, items: r.items, total: r.total, page: 1, at: Date.now() };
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
		hs.forMe = !hs.forMe;
	}

	function toggleBookmarked() {
		if (!session.authed) {
			toast.show(t('home.bookmarkedNeedLogin'), {
				label: t('common.login'),
				href: resolve('/login')
			});
			return;
		}
		hs.bookmarked = !hs.bookmarked;
	}

	/** 대상자 칩 (여러 개 선택). 재학생을 끄면 학년 선택도 지운다 */
	function toggleAudience(a: Affiliation) {
		hs.audience = hs.audience.includes(a)
			? hs.audience.filter((x) => x !== a)
			: [...hs.audience, a];
		if (!hs.audience.includes('undergrad')) hs.grades = [];
	}
	function toggleGrade(g: number) {
		hs.grades = hs.grades.includes(g) ? hs.grades.filter((x) => x !== g) : [...hs.grades, g];
	}

	function toggleUnread() {
		if (!session.authed) {
			toast.show(t('home.unreadNeedLogin'), { label: t('common.login'), href: resolve('/login') });
			return;
		}
		hs.unread = !hs.unread;
	}

	async function loadMore() {
		const list = current;
		if (!list || loadingMore) return;
		loadingMore = true;
		try {
			const r = await api.getNotices({ ...params, page: list.page + 1, size: PAGE_SIZE });
			const seen = new Set(list.items.map((n) => n.id));
			list.items.push(...r.items.filter((n) => !seen.has(n.id)));
			list.total = r.total;
			list.page += 1;
		} catch {
			/* 다음에 다시 누르면 된다 */
		} finally {
			loadingMore = false;
		}
	}

	/** 로그인했고 읽지 않은 공지가 0건 */
	const noUnread = $derived(home?.unreadCount === 0);
	/** 로그인 사용자는 배너를 누르면 페이지를 옮기지 않고 아래 목록을 '읽지 않은 공지만'으로 */
	const unreadInPlace = $derived(session.authed && !noUnread);

	let noticeSection = $state<HTMLElement>();
	const bannerClass = 'group block w-full px-6 pt-6 pb-6 text-left md:px-7 md:pt-7 md:pb-7';
	const bannerHover = 'transition-colors hover:bg-white/[0.03]';

	/**
	 * 아래 공지 목록을 '맞춤' + '읽지 않은 공지'로 바꾸고 그 위치로 스크롤.
	 * 배너 숫자(unread_count)가 읽지 않은 맞춤 공지 수라서 같은 기준으로 맞춘다 (알림의 /?unread=1 도 이 함수)
	 */
	function showUnread() {
		hs.clearFilters();
		hs.forMe = true;
		hs.unread = true;
		scrollToNotices();
	}

	function scrollToNotices() {
		const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
		noticeSection?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
	}

	/*
	 * 새 공지 묶음 알림을 누르면 홈이 /?unread=1 로 열린다 (서비스워커가 payload 의 url 로 이동).
	 * 로그인 확인과 목록 영역이 준비된 뒤 한 번만 '읽지 않은 공지 보기'와 같은 상태로 만들고, 주소에서 쿼리를 지운다
	 * (새로고침·뒤로가기로 다시 실행되지 않게). 비로그인이면 일반 홈 + 로그인 안내
	 */
	let unreadLinkHandled = false;
	let scrollWhenReady = $state(false);
	$effect(() => {
		if (!scrollWhenReady || home === null || notices === null) return;
		scrollWhenReady = false;
		tick().then(() => requestAnimationFrame(() => scrollToNotices()));
	});
	$effect(() => {
		if (page.url.searchParams.get('unread') !== '1') {
			unreadLinkHandled = false;
			return;
		}
		if (session.status === 'loading' || !noticeSection || unreadLinkHandled) return;
		unreadLinkHandled = true;
		const authed = session.authed;
		untrack(() => {
			// 같은 홈 안에서 주소만 바꾼다 (기록 대체, 스크롤·포커스 유지)
			goto(resolve('/'), { replace: true, reset: false });
			if (!authed) {
				toast.show(t('home.unreadNeedLogin'), {
					label: t('common.login'),
					href: resolve('/login')
				});
				return;
			}
			// 목록이 그려진 뒤에 스크롤해야 위치가 맞는다. 새로 열린 홈은 위쪽(브리핑 카드 등)이 늦게 채워지므로
			// 홈 데이터와 새 목록이 들어온 뒤 한 번 더 맞춘다
			tick().then(() =>
				requestAnimationFrame(() => {
					showUnread();
					scrollWhenReady = true;
				})
			);
		});
	});

	/** 지금 시간대(점심 전이면 점심, 이후엔 저녁)에 맞는 식단 하나 */
	const todayMeal = $derived.by(() => {
		const time = new Date().getHours() < 14 ? 'lunch' : 'dinner';
		for (const c of home?.todayMeals ?? []) {
			const m = c.meals.find((x) => x.time === time) ?? c.meals[0];
			if (m) return { cafeteria: c, meal: m };
		}
		return null;
	});

	/** 오늘 식단이 없을 때 서버가 주는 안내 (예: 방학 중 미운영) — 없으면 기본 문구 */
	const noMealMessage = $derived(home?.todayMeals.find((c) => c.message)?.message);

	const greeting = $derived(
		session.user ? t('home.greetingUser', { name: session.user.nickname }) : t('home.greeting')
	);
</script>

<Seo title="Suriefing" />

<!-- 세부 필터·대상자 칩 -->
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

{#snippet upcomingSection(cls: string)}
	{#if schedule.upcoming.length}
		<section class={cls}>
			<div class="mb-3 flex items-baseline justify-between">
				<h2 class="text-[17px] font-bold tracking-tight">{t('home.upcoming')}</h2>
				<a href={resolve('/schedule')} class="text-[13.5px] font-medium text-fg-3"
					>{t('common.all')}</a
				>
			</div>
			<UpcomingList events={schedule.upcoming} variant="scroll" limit={8} />
		</section>
	{/if}
{/snippet}

{#snippet bannerBody()}
	<span class="block text-[13px] font-medium text-white/60 tabular md:hidden">
		{formatDayLong(today)}
	</span>
	<span class="mt-1 block text-[22px] leading-snug font-bold tracking-tight md:mt-0 md:text-[26px]">
		{#if home?.unreadCount != null}
			{t('home.unreadNotices', { n: home.unreadCount })}
		{:else}
			{t('home.newNotices', { n: home?.newCount ?? 0 })}
		{/if}<br class="sm:hidden" />
		{t('home.closingThisWeek', { n: home?.deadlineWeekCount ?? 0 })}
	</span>
	{#if !noUnread}
		<span
			class="mt-2 inline-flex items-center gap-0.5 text-[13.5px] font-medium text-white/65 transition-colors group-hover:text-white"
		>
			{t('home.viewUnread')}
			<Icon name="chevron-right" size={16} />
		</span>
	{/if}
{/snippet}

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
				<!-- 로그인: 아래 목록을 '읽지 않은 공지만'으로 바꾸고 스크롤(버튼) / 비로그인: 읽지 않은 공지 페이지(로그인 안내) / 0건: 누를 수 없음 -->
				{#if noUnread}
					<div class={bannerClass}>{@render bannerBody()}</div>
				{:else if unreadInPlace}
					<button type="button" onclick={showUnread} class="{bannerClass} {bannerHover}">
						{@render bannerBody()}
					</button>
				{:else}
					<a href={resolve('/notices')} class="{bannerClass} {bannerHover}">
						{@render bannerBody()}
					</a>
				{/if}
			</section>

			<!-- 알림이 꺼진 로그인 사용자에게 알림 켜기 안내 -->
			<NotifyPrompt />

			<!-- 다가오는 일정: 태블릿은 공지 위, 모바일은 공지 아래 (PC 는 오른쪽 패널) -->
			{@render upcomingSection('mt-8 hidden md:block xl:hidden')}

			<!-- 공지 -->
			<!-- scroll-mt: 모바일 상단 바(h-14)에 가리지 않게 -->
			<section
				bind:this={noticeSection}
				class="mt-8 scroll-mt-16 md:mt-10 md:scroll-mt-6"
				aria-labelledby="notice-heading"
			>
				<div class="flex items-center justify-between">
					<h2 id="notice-heading" class="text-[17px] font-bold tracking-tight md:text-[19px]">
						{t('home.notices')}
					</h2>
					<Segmented
						label={t('home.sort')}
						bind:value={hs.sort}
						options={[
							{ value: 'importance', label: t('home.sortImportance') },
							{ value: 'latest', label: t('home.sortLatest') },
							{ value: 'deadline', label: t('home.sortDeadline') }
						]}
					/>
				</div>

				<!-- 공지 검색 (제목·요약·본문) -->
				<div class="mt-3 flex gap-2" role="search">
					<div class="relative min-w-0 flex-1">
						<Icon
							name="search"
							size={18}
							class="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-fg-3"
						/>
						<input
							type="search"
							bind:value={hs.query}
							maxlength={100}
							placeholder={t('home.searchPlaceholder')}
							aria-label={t('home.search')}
							enterkeyhint="search"
							autocomplete="off"
							onkeydown={(e) => e.key === 'Enter' && (hs.search = hs.query.trim())}
							class="h-11 w-full rounded-xl border border-line bg-surface pr-11 pl-10 text-[15px] transition-colors placeholder:text-fg-3 focus:border-fg-3 focus:outline-none [&::-webkit-search-cancel-button]:appearance-none"
						/>
						{#if hs.query}
							<button
								type="button"
								onclick={() => (hs.query = hs.search = '')}
								class="absolute top-1/2 right-1.5 flex size-8 -translate-y-1/2 items-center justify-center rounded-full text-fg-3 hover:bg-subtle hover:text-fg-2"
								aria-label={t('home.searchClear')}
							>
								<Icon name="x" size={16} />
							</button>
						{/if}
					</div>
					<!-- 세부 필터(저장한 공지만·대상) 펼치기 -->
					<button
						type="button"
						onclick={() => (hs.filterOpen = !hs.filterOpen)}
						aria-expanded={hs.filterOpen}
						aria-controls="home-detail-filters home-extra-filters"
						aria-label={t('home.filterToggle')}
						title={t('home.filterToggle')}
						class="relative flex size-11 shrink-0 items-center justify-center rounded-xl border transition-colors
							{hs.filterOpen
							? 'border-transparent bg-accent-soft text-accent-ink'
							: 'border-line bg-surface text-fg-2 hover:border-line-strong'}"
					>
						<Icon name="filter" size={18} />
						{#if hiddenFilterCount > 0}
							<span
								class="absolute -top-1 -right-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-cyan px-1 text-[10px] font-bold text-navy"
								aria-label={t('home.filterActive', { n: hiddenFilterCount })}
								>{hiddenFilterCount}</span
							>
						{/if}
					</button>
				</div>

				<div
					class="-mx-4 mt-3 flex [scrollbar-width:none] gap-1.5 overflow-x-auto px-4 pb-1 md:mx-0 md:flex-wrap md:px-0"
					role="group"
					aria-label={t('home.channelFilter')}
				>
					<button
						type="button"
						onclick={() => (hs.channel = null)}
						aria-pressed={hs.channel === null}
						class="h-8 shrink-0 rounded-full px-3.5 text-[13.5px] font-medium transition-colors
							{hs.channel === null
							? 'bg-brand text-on-brand'
							: 'border border-line bg-surface text-fg-2 hover:border-line-strong'}"
					>
						{t('common.all')}
					</button>
					{#each channels as c (c.key)}
						<button
							type="button"
							onclick={() => (hs.channel = c.key)}
							aria-pressed={hs.channel === c.key}
							class="h-8 shrink-0 rounded-full px-3.5 text-[13.5px] font-medium transition-colors
								{hs.channel === c.key
								? 'bg-brand text-on-brand'
								: 'border border-line bg-surface text-fg-2 hover:border-line-strong'}"
						>
							{channelName(c)}
						</button>
					{/each}
				</div>

				<!-- 세부 필터: 채널과 함께 걸린다 -->
				<div
					class="mt-2 flex flex-wrap gap-1.5"
					id="home-detail-filters"
					role="group"
					aria-label={t('home.detailFilter')}
				>
					{@render toggle(hs.forMe && session.authed, t('home.onlyForMe'), toggleForMe)}
					{@render toggle(
						hs.important,
						t('home.onlyImportant'),
						() => (hs.important = !hs.important)
					)}
					{@render toggle(hs.unread && session.authed, t('home.onlyUnread'), toggleUnread)}
					<!-- 아이콘으로 펼쳤을 때만 같은 줄 맨 오른쪽에 -->
					{#if hs.filterOpen}
						<span class="flex" in:appear>
							{@render toggle(
								hs.bookmarked && session.authed,
								t('home.onlyBookmarked'),
								toggleBookmarked
							)}
						</span>
					{/if}
				</div>

				<!-- 아이콘으로 펼치는 대상자 필터(여러 개 선택, 합집합. 재학생을 켜면 학년) -->
				{#if hs.filterOpen}
					<div id="home-extra-filters" transition:reveal>
						<div
							class="mt-1.5 flex flex-wrap items-center gap-1.5"
							role="group"
							aria-label={t('home.audience')}
						>
							<span class="px-1 text-[12.5px] font-medium text-fg-3">{t('home.audience')}</span>
							{#each ['staff', 'grad', 'undergrad'] as const as a (a)}
								{@render toggle(hs.audience.includes(a), t(`home.audience.${a}`), () =>
									toggleAudience(a)
								)}
							{/each}
						</div>
						{#if hs.audience.includes('undergrad')}
							<div
								class="mt-1.5 flex flex-wrap gap-1.5 pl-[2.6rem]"
								role="group"
								aria-label={t('my.gradeLabel')}
							>
								{#each [1, 2, 3, 4, 5] as g (g)}
									{@render toggle(
										hs.grades.includes(g),
										g === 5 ? t('my.extraSemester') : t('my.grade', { n: g }),
										() => toggleGrade(g)
									)}
								{/each}
							</div>
						{/if}
					</div>
				{/if}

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
							{hs.search
								? t('home.searchEmpty', { q: hs.search })
								: anyFilter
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

				{#if current && current.items.length < total}
					<button
						type="button"
						onclick={loadMore}
						disabled={loadingMore}
						class="mt-4 h-11 w-full rounded-xl border border-line bg-surface text-[14px] font-medium text-fg-2 hover:text-fg disabled:opacity-60"
					>
						{t('home.loadMore')}
						<span class="text-fg-3 tabular">({current.items.length}/{total})</span>
					</button>
				{/if}
				<p class="mt-3 px-1 pb-8 text-[12px] text-fg-3">{t('home.aiNotice')}</p>
			</section>

			{@render upcomingSection('mt-4 pb-8 md:hidden')}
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
						{#if todayMeal.cafeteria.notice}
							<p class="mt-2 text-[12.5px] leading-relaxed text-accent-ink">
								{todayMeal.cafeteria.notice}
							</p>
						{/if}
					{:else}
						<p class="mt-3 text-[13.5px] text-fg-3">{noMealMessage ?? t('home.noMealToday')}</p>
					{/if}
				</section>
			</div>
		</aside>
	</div>
</div>
