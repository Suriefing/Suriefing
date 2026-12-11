<script lang="ts">
	/*
	 * 읽지 않은 공지 — 홈 브리핑 카드에서 들어온다.
	 * 최근 7일 안에 올라온 공지 중 아직 열어보지 않은 것만 (서버 GET /posts?unread=true).
	 * 공지를 열고 돌아오면 목록을 다시 받아 읽은 공지는 빠진다. 비로그인은 로그인 안내.
	 */
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import NoticeItem from '#lib/components/NoticeItem.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Segmented from '#lib/components/Segmented.svelte';
	import Seo from '#lib/components/Seo.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import { session } from '#lib/stores/session.svelte.ts';
	import type { Notice, NoticeSort } from '#lib/types.ts';

	const PAGE_SIZE = 20;

	let sort = $state<NoticeSort>('latest');
	let notices = $state<Notice[] | null>(null);
	let total = $state(0);
	let page = $state(1);
	let failed = $state(false);
	let loadingMore = $state(false);

	$effect(() => {
		if (!session.authed) return;
		void session.user?.id;
		const params = { sort, unread: true, page: 1, size: PAGE_SIZE };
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
			.catch(() => !stale && (failed = true));
		return () => (stale = true);
	});

	async function loadMore() {
		if (!notices || loadingMore) return;
		loadingMore = true;
		try {
			const r = await api.getNotices({ sort, unread: true, page: page + 1, size: PAGE_SIZE });
			const seen = new Set(notices.map((n) => n.id));
			notices = [...notices, ...r.items.filter((n) => !seen.has(n.id))];
			total = r.total;
			page += 1;
		} catch {
			/* 다시 누르면 된다 */
		} finally {
			loadingMore = false;
		}
	}
</script>

<Seo title="{t('unread.title')} | Suriefing" />

<div class="mx-auto w-full max-w-3xl md:px-8">
	<PageHeader title={t('unread.title')} description={t('unread.description')} back={resolve('/')} />

	<div class="px-4 pb-10 md:px-0">
		{#if session.status === 'loading'}
			<div class="mt-4 space-y-2 md:mt-0">
				<Skeleton class="h-4 w-40" />
				<Skeleton class="h-20 w-full" />
			</div>
		{:else if session.status === 'guest'}
			<section class="mt-4 rounded-3xl border border-line bg-surface p-6 md:mt-0 md:p-8">
				<h2 class="text-[19px] leading-snug font-bold tracking-tight">{t('unread.guestTitle')}</h2>
				<p class="mt-2 text-[14.5px] text-fg-2">{t('unread.guestBody')}</p>
				<a
					href={resolve('/login')}
					class="mt-6 flex h-12 items-center justify-center rounded-xl bg-brand text-[15px] font-semibold text-on-brand hover:bg-brand-hover md:max-w-xs"
				>
					{t('common.login')}
				</a>
			</section>
		{:else}
			<div class="mt-4 flex items-center justify-between md:mt-0">
				<p class="text-[14px] text-fg-2 tabular">
					{#if notices}{t('unread.count', { n: total })}{/if}
				</p>
				<Segmented
					label={t('home.sort')}
					bind:value={sort}
					options={[
						{ value: 'latest', label: t('home.sortLatest') },
						{ value: 'importance', label: t('home.sortImportance') },
						{ value: 'deadline', label: t('home.sortDeadline') }
					]}
				/>
			</div>

			<div
				class="-mx-4 mt-3 divide-y divide-line border-y border-line bg-surface md:mx-0 md:overflow-hidden md:rounded-2xl md:border"
			>
				{#if failed}
					<p class="px-5 py-12 text-center text-[14px] text-fg-3">{t('home.loadFailed')}</p>
				{:else if notices === null}
					{#each { length: 4 }, i (i)}
						<div class="space-y-2.5 px-5 py-5">
							<Skeleton class="h-3 w-16" />
							<Skeleton class="h-4 w-4/5" />
							<Skeleton class="h-3.5 w-3/5" />
						</div>
					{/each}
				{:else if notices.length === 0}
					<div class="px-5 py-14 text-center">
						<p class="text-[15px] font-semibold">{t('unread.emptyTitle')}</p>
						<p class="mt-1 text-[13.5px] text-fg-3">{t('unread.emptyBody')}</p>
						<a
							href={resolve('/')}
							class="mt-5 inline-flex h-10 items-center rounded-full border border-line-strong px-4 text-[13.5px] font-medium text-fg-2 hover:text-fg"
							>{t('unread.toHome')}</a
						>
					</div>
				{:else}
					{#each notices as notice, i (notice.id)}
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
		{/if}
	</div>
</div>
