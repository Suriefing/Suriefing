<script lang="ts">
	import Seo from '#lib/components/Seo.svelte';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { CAMPUS_CENTER, buildingName } from '#lib/campus.ts';
	import CampusMap from '#lib/components/CampusMap.svelte';
	import FloorGuide from '#lib/components/FloorGuide.svelte';
	import { hasFloors, loadFloors, type BuildingFloors } from '#lib/floors.ts';
	import Icon from '#lib/components/Icon.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Segmented from '#lib/components/Segmented.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import { i18n, t } from '#lib/i18n/index.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';
	import type { Building, Notice } from '#lib/types.ts';

	let buildings = $state<Building[] | null>(null);
	let relatedNotices = $state<{ id: string; items: Notice[] } | null>(null);
	let selectedId = $state<string | null>(null);
	let filter = $state<'all' | 'followed'>('all');
	let query = $state('');
	let mapRef = $state<ReturnType<typeof CampusMap>>();
	let floorBuilding = $state<Building | null>(null);
	let floorSummary = $state<{ id: string; data: BuildingFloors } | null>(null);

	// 건물 목록(공지 수·팔로우 여부 포함) — 로그인 상태가 바뀌면 다시 받는다
	$effect(() => {
		if (session.status === 'loading') return;
		void session.user?.id;
		let stale = false;
		api
			.getBuildings()
			.then((b) => !stale && (buildings = b))
			.catch(() => !stale && (buildings = []));
		return () => (stale = true);
	});

	const name = (b: Building) => buildingName(b, i18n.lang);
	const followed = $derived((buildings ?? []).filter((b) => b.followed).map((b) => b.id));
	const visible = $derived.by(() => {
		const q = query.trim().toLowerCase().replace(/\s/g, '');
		return (buildings ?? []).filter(
			(b) =>
				(filter === 'all' || followed.includes(b.id)) &&
				(!q || (b.name + b.nameEn).toLowerCase().replace(/\s/g, '').includes(q))
		);
	});
	const selected = $derived(buildings?.find((b) => b.id === selectedId) ?? null);

	// 선택한 건물의 최근 공지 (백엔드에 연결된 건물만)
	$effect(() => {
		const b = selected;
		if (!b || b.apiId === undefined) return;
		let stale = false;
		api
			.getNotices({ buildingId: b.apiId, sort: 'latest', size: 3 })
			.then((r) => !stale && (relatedNotices = { id: b.id, items: r.items }))
			.catch(() => {});
		return () => (stale = true);
	});

	// 선택한 건물의 층·호실 수 (카드에 요약 표시)
	$effect(() => {
		const id = selectedId;
		if (!id || !hasFloors(id)) return;
		loadFloors(id)
			?.then((data) => (floorSummary = { id, data }))
			.catch(() => {});
	});

	async function toggleFollow(b: Building) {
		if (!session.authed) {
			toast.show(t('map.loginToFollow'), { label: t('common.login'), href: resolve('/login') });
			return;
		}
		const follow = !b.followed;
		// 같은 백엔드 건물을 가리키는 건물(기숙사 A·B·C동 등)은 함께 바꾼다
		const setFollowed = (value: boolean) =>
			(buildings = (buildings ?? []).map((x) =>
				x.apiId !== undefined && x.apiId === b.apiId ? { ...x, followed: value } : x
			));
		setFollowed(follow);
		try {
			await api.setFollow(b, follow);
			toast.show(t(follow ? 'map.followed' : 'map.unfollowed', { name: name(b) }));
		} catch {
			setFollowed(!follow);
			toast.show(t('common.retryLater'));
		}
	}
</script>

<Seo title={`${t('map.title')} | Suriefing`} />

{#snippet followButton(b: Building, size: 'sm' | 'md' = 'sm')}
	<!-- 백엔드에 없는 건물(apiId 없음)은 팔로우할 수 없다 -->
	{#if b.apiId !== undefined}
		{@const on = !!b.followed}
		<button
			type="button"
			onclick={(e) => {
				e.stopPropagation();
				toggleFollow(b);
			}}
			aria-pressed={on}
			class="shrink-0 rounded-full font-medium transition-colors
			{size === 'sm' ? 'h-8 px-3 text-[12.5px]' : 'h-10 px-4 text-[14px]'}
			{on
				? 'border border-line-strong bg-surface text-fg-2 hover:text-fg'
				: 'bg-brand text-on-brand hover:bg-brand-hover'}"
		>
			{on ? t('map.following') : t('map.follow')}
		</button>
	{/if}
{/snippet}

{#snippet buildingDetail(b: Building)}
	{@const related = relatedNotices?.id === b.id ? relatedNotices.items : []}
	<div class="flex items-start justify-between gap-3">
		<div class="min-w-0">
			<p class="text-[12.5px] text-fg-3">{t(`map.category.${b.category}`)}</p>
			<h2 class="mt-0.5 text-[18px] leading-snug font-bold tracking-tight">{name(b)}</h2>
		</div>
		{@render followButton(b, 'md')}
	</div>
	{#if hasFloors(b.id)}
		{@const summary = floorSummary?.id === b.id ? floorSummary.data : null}
		<button
			type="button"
			onclick={() => (floorBuilding = b)}
			class="mt-3 flex w-full items-center gap-3 rounded-xl border border-line bg-canvas px-3.5 py-2.5 text-left transition-colors hover:border-line-strong"
		>
			<span class="text-[14px] font-semibold">{t('floors.open')}</span>
			<span class="min-w-0 flex-1 truncate text-[12.5px] text-fg-3 tabular">
				{summary ? t('floors.summary', { f: summary.floors.length, r: summary.roomCount }) : ''}
			</span>
			<Icon name="chevron-right" size={16} class="text-fg-3" />
		</button>
	{/if}
	{#if related.length}
		<ul class="mt-4 divide-y divide-line border-t border-line">
			{#each related.slice(0, 3) as n (n.id)}
				<li>
					<a
						href={resolve('/notices/[id]', { id: n.id })}
						class="flex items-center gap-2 py-2.5 text-[14px] text-fg-2 hover:text-fg"
					>
						<span class="min-w-0 flex-1 truncate">{n.title}</span>
						<Icon name="chevron-right" size={16} class="text-fg-3" />
					</a>
				</li>
			{/each}
		</ul>
	{:else}
		<p class="mt-4 border-t border-line pt-3 text-[13px] text-fg-3">{t('map.noRelated')}</p>
	{/if}
{/snippet}

<div class="flex flex-col md:h-dvh md:px-8">
	<PageHeader title={t('map.title')} description={t('map.description')} />

	<div class="flex min-h-0 flex-1 flex-col md:flex-row md:gap-6 md:pb-8">
		<!-- 지도 -->
		<div
			class="relative h-[52dvh] shrink-0 overflow-hidden md:order-2 md:h-auto md:flex-1 md:rounded-2xl md:border md:border-line"
		>
			<CampusMap
				bind:this={mapRef}
				buildings={buildings ?? []}
				center={CAMPUS_CENTER}
				lang={i18n.lang}
				{selectedId}
				{followed}
				onselect={(id) => (selectedId = id)}
			/>
			<button
				type="button"
				onclick={() => {
					selectedId = null;
					mapRef?.recenter();
				}}
				class="absolute top-3 right-3 z-[500] flex size-10 items-center justify-center rounded-xl border border-line bg-surface text-fg-2 hover:text-fg"
				aria-label={t('map.recenter')}
			>
				<Icon name="locate" />
			</button>

			<!-- 모바일·태블릿: 선택한 건물 카드 (지도 위) -->
			{#if selected}
				<div
					class="absolute inset-x-3 bottom-3 z-[500] rounded-2xl border border-line bg-surface p-4 shadow-lg shadow-black/5 xl:hidden"
				>
					<button
						type="button"
						onclick={() => (selectedId = null)}
						class="absolute top-2 right-2 flex size-8 items-center justify-center rounded-full text-fg-3 hover:bg-subtle"
						aria-label={t('common.close')}
					>
						<Icon name="x" size={16} />
					</button>
					<div class="pr-6">{@render buildingDetail(selected)}</div>
				</div>
			{/if}
		</div>

		<!-- 건물 목록 -->
		<aside class="flex min-h-0 flex-col md:order-1 md:w-80 md:shrink-0 xl:w-96">
			<div class="flex items-center justify-between px-4 pt-4 pb-2 md:px-0 md:pt-0">
				<h2 class="text-[15px] font-bold">
					{t('map.buildings')} <span class="font-medium text-fg-3 tabular">{visible.length}</span>
				</h2>
				<Segmented
					label={t('map.filter')}
					bind:value={filter}
					options={[
						{ value: 'all', label: t('common.all') },
						{ value: 'followed', label: t('map.following') }
					]}
				/>
			</div>

			<div class="px-4 pb-3 md:px-0">
				<input
					type="search"
					bind:value={query}
					placeholder={t('map.search')}
					aria-label={t('map.search')}
					class="h-10 w-full rounded-xl border border-line bg-surface px-3.5 text-[14px] placeholder:text-fg-3 focus:border-fg-3 focus:outline-none"
				/>
			</div>

			<!-- PC: 선택 건물 상세 -->
			{#if selected}
				<div class="mb-3 hidden rounded-2xl border border-line bg-surface p-5 xl:block">
					{@render buildingDetail(selected)}
				</div>
			{/if}

			<div
				class="min-h-0 flex-1 pb-6 md:overflow-y-auto md:rounded-2xl md:border md:border-line md:bg-surface md:pb-0"
			>
				{#if buildings === null}
					<div class="space-y-4 p-4">
						{#each { length: 6 }, i (i)}<Skeleton class="h-10 w-full" />{/each}
					</div>
				{:else if visible.length === 0}
					<p class="px-4 py-12 text-center text-[13.5px] text-fg-3">
						{filter === 'followed' && !query ? t('map.noFollowed') : t('map.noBuildings')}
					</p>
				{:else}
					<ul class="divide-y divide-line border-y border-line bg-surface md:border-0">
						{#each visible as b (b.id)}
							{@const count = b.noticeCount ?? 0}
							<li>
								<div
									role="button"
									tabindex="0"
									onclick={() => (selectedId = b.id)}
									onkeydown={(e) => (e.key === 'Enter' || e.key === ' ') && (selectedId = b.id)}
									class="flex cursor-pointer items-center gap-3 px-4 py-3 transition-colors md:px-5
										{selectedId === b.id ? 'bg-brand-soft' : 'hover:bg-subtle/60'}"
								>
									<div class="min-w-0 flex-1">
										<p class="truncate text-[14.5px] font-semibold">{name(b)}</p>
										<p class="mt-0.5 text-[12.5px] text-fg-3">
											{t(`map.category.${b.category}`)}{#if count}<span class="mx-1">·</span>{t(
													'map.noticeCount',
													{ n: count }
												)}{/if}
										</p>
									</div>
									{@render followButton(b)}
								</div>
							</li>
						{/each}
					</ul>
				{/if}
			</div>
			<p class="hidden px-1 pt-3 text-[11px] text-fg-3 md:block">{t('map.source')}</p>
		</aside>
	</div>
</div>

<FloorGuide building={floorBuilding} onclose={() => (floorBuilding = null)} />
