<script lang="ts">
	import { untrack } from 'svelte';
	import Seo from '#lib/components/Seo.svelte';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { CAMPUS_CENTER, buildingName } from '#lib/campus.ts';
	import {
		alertTone,
		alertWhen,
		currentKinds,
		type AlertKind,
		type CampusAlert
	} from '#lib/building-alerts.ts';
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
	import { mapState } from '#lib/stores/map.svelte.ts';
	import type { Building, Notice } from '#lib/types.ts';

	// 선택·필터·검색어·지도 위치·건물 목록은 페이지 밖 저장소에 — 공지를 보고 돌아와도 그대로
	const ms = mapState;
	/** 이 화면에 들어올 때 되살릴 지도 위치 (있으면 처음 맞춤·선택 건물로 이동을 하지 않는다) */
	const restoredView = ms.view;
	let relatedNotices = $state<{ id: string; items: Notice[] } | null>(null);
	let mapRef = $state<ReturnType<typeof CampusMap>>();
	let floorBuilding = $state<Building | null>(null);
	let floorSummary = $state<{ id: string; data: BuildingFloors } | null>(null);

	// 건물 목록(공지 수·팔로우 여부 포함)과 건물 소식(정전·단수·인터넷·공사·행사·개방).
	// 소식은 백엔드가 공지 분석에서 만든다 — 건물별은 GET /buildings 의 alerts,
	// 특정 건물이 없는 캠퍼스 전체 소식은 GET /campus/alerts.
	// 로그인 상태·계정이 바뀌면 처음 상태로 되돌리고 다시 받는다. 받은 지 5분 안이면 그대로 쓴다
	$effect(() => {
		if (session.status === 'loading') return;
		const owner = session.user?.id ?? null;
		return untrack(() => {
			if (ms.owner !== owner) {
				if (ms.owner !== undefined) ms.reset();
				ms.owner = owner;
			}
			if (ms.isFresh()) return;
			let stale = false;
			api
				.getBuildings()
				.then((b) => {
					if (stale) return;
					ms.buildings = b;
					ms.at = Date.now();
				})
				.catch(() => !stale && ms.buildings === null && (ms.buildings = []));
			api
				.getCampusAlerts()
				.then((a) => !stale && (ms.campusAlerts = a))
				.catch(() => {});
			return () => (stale = true);
		});
	});

	// 돌아왔을 때 선택한 건물이 목록(태블릿·PC 의 스크롤 영역) 밖이면 한 번 보이게
	let listEl = $state<HTMLElement>();
	let revealed = false;
	$effect(() => {
		if (revealed || !listEl || !ms.selectedId || !restoredView || !ms.buildings) return;
		revealed = true;
		if (matchMedia('(max-width: 767px)').matches) return; // 모바일은 브라우저 스크롤 복원에 맡긴다
		listEl
			.querySelector(`[data-building="${CSS.escape(ms.selectedId)}"]`)
			?.scrollIntoView({ block: 'nearest' });
	});
	const alertsOf = (b: Building) => b.alerts ?? [];
	/** 같은 공지의 소식이 세부 일정마다 여러 개일 수 있어 날짜·시각까지 넣은 key */
	const alertKey = (a: CampusAlert, i: number) =>
		`${a.postId}:${a.startDate}:${a.startTime ?? ''}:${i}`;
	/** 지도 마커에 붙일 소식 글자 (건물 id → '정전·단수') — 지금 진행 중인 것만 */
	const markerAlerts = $derived.by(() => {
		const out: Record<string, { label: string; kind: AlertKind }> = {};
		for (const b of ms.buildings ?? []) {
			const kinds = currentKinds(alertsOf(b));
			// 마커 색은 가장 급한 종류, 글자는 진행 중인 종류 모두
			if (kinds.length)
				out[b.id] = { label: kinds.map((k) => t(`map.alert.${k}`)).join('·'), kind: kinds[0] };
		}
		return out;
	});

	const name = (b: Building) => buildingName(b, i18n.lang);
	const subtitle = (b: Building) => (i18n.lang === 'en' ? b.subtitleEn : b.subtitle);

	/** 지도 마커·목록에서 건물을 누르면 선택, 이미 선택한 건물을 다시 누르면 선택 해제 (지도 시점은 그대로) */
	function toggleSelect(id: string) {
		ms.selectedId = ms.selectedId === id ? null : id;
	}
	/** 목록에서 건물을 고르면 (모바일) 지도와 건물 카드가 보이게 맨 위로 */
	function pick(id: string) {
		toggleSelect(id);
		if (ms.selectedId && matchMedia('(max-width: 767px)').matches)
			window.scrollTo({ top: 0, behavior: 'smooth' });
	}
	const followed = $derived((ms.buildings ?? []).filter((b) => b.followed).map((b) => b.id));
	const visible = $derived.by(() => {
		const q = ms.query.trim().toLowerCase().replace(/\s/g, '');
		return (ms.buildings ?? []).filter(
			(b) =>
				(ms.filter === 'all' || followed.includes(b.id)) &&
				(!q ||
					[b.name, b.nameEn, b.subtitle, b.subtitleEn]
						.join('')
						.toLowerCase()
						.replace(/\s/g, '')
						.includes(q))
		);
	});
	const selected = $derived(ms.buildings?.find((b) => b.id === ms.selectedId) ?? null);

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
		const id = ms.selectedId;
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
		// 같은 백엔드 건물을 가리키는 건물이 여럿이면 함께 바꾼다
		const setFollowed = (value: boolean) =>
			(ms.buildings = (ms.buildings ?? []).map((x) =>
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

{#snippet alertChip(kind: AlertKind)}
	<span class="shrink-0 rounded px-1.5 py-px text-[11.5px] font-semibold {alertTone(kind)}"
		>{t(`map.alert.${kind}`)}</span
	>
{/snippet}

{#snippet alertBody(a: CampusAlert, where?: string)}
	{@render alertChip(a.kind)}
	<span class="min-w-0 flex-1">
		<span class="flex items-center gap-1.5">
			{#if where}<span class="shrink-0 font-semibold">{where}</span>{/if}
			<span class="truncate font-medium">{a.activityTitle}</span>
		</span>
		<span class="block truncate text-[12px] text-fg-3 tabular">
			{[!a.active && t('map.alertUpcoming'), alertWhen(a), a.location].filter(Boolean).join(' · ')}
		</span>
	</span>
{/snippet}

{#snippet alertRow(a: CampusAlert, where?: string)}
	<!-- 소식 한 줄: 종류 · 활동 이름 / 기간(곧 시작이면 '예정') · 장소 — 공지가 있으면 누르면 원래 공지 -->
	{#if a.postId}
		<a
			href={resolve('/notices/[id]', { id: a.postId })}
			class="flex items-center gap-2 rounded-xl bg-canvas px-3 py-2 text-[13.5px] transition-colors hover:bg-subtle"
		>
			{@render alertBody(a, where)}
			<Icon name="chevron-right" size={15} class="shrink-0 text-fg-3" />
		</a>
	{:else}
		<!-- 공지 없이 등록된 소식(공사 등) -->
		<div class="flex items-center gap-2 rounded-xl bg-canvas px-3 py-2 text-[13.5px]">
			{@render alertBody(a, where)}
		</div>
	{/if}
{/snippet}

{#snippet buildingDetail(b: Building)}
	{@const buildingAlerts = alertsOf(b)}
	<!-- 소식으로 이미 보여준 공지는 관련 공지에서 뺀다 -->
	{@const related = (relatedNotices?.id === b.id ? relatedNotices.items : []).filter(
		(n) => !buildingAlerts.some((a) => a.postId === n.id)
	)}
	<div class="flex items-start justify-between gap-3">
		<div class="min-w-0">
			<p class="text-[12.5px] text-fg-3">{t(`map.category.${b.category}`)}</p>
			<h2 class="mt-0.5 text-[18px] leading-snug font-bold tracking-tight">{name(b)}</h2>
			{#if subtitle(b)}<p class="text-[12.5px] text-fg-3">{subtitle(b)}</p>{/if}
		</div>
		{@render followButton(b, 'md')}
	</div>
	{#if buildingAlerts.length}
		<!-- 이 건물의 소식 (진행 중 + 30일 안에 시작) -->
		<ul class="mt-3 space-y-1.5">
			{#each buildingAlerts as a, i (alertKey(a, i))}
				<li>{@render alertRow(a)}</li>
			{/each}
		</ul>
	{/if}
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
				buildings={ms.buildings ?? []}
				center={CAMPUS_CENTER}
				initialView={restoredView}
				lang={i18n.lang}
				selectedId={ms.selectedId}
				{followed}
				alerts={markerAlerts}
				onselect={toggleSelect}
				onviewchange={(v) => (ms.view = v)}
			/>
			<button
				type="button"
				onclick={() => {
					ms.selectedId = null;
					mapRef?.recenter();
				}}
				class="absolute top-3 right-3 z-[500] flex size-10 items-center justify-center rounded-xl border border-line bg-surface text-fg-2 hover:text-fg"
				aria-label={t('map.recenter')}
			>
				<Icon name="locate" />
			</button>

			<!-- 태블릿: 선택한 건물 카드 (지도 위). 모바일은 지도를 가리지 않게 지도 아래에 둔다 -->
			{#if selected}
				<div
					class="absolute inset-x-3 bottom-3 z-[500] hidden rounded-2xl border border-line bg-surface p-4 shadow-lg shadow-black/5 md:block xl:hidden"
				>
					<button
						type="button"
						onclick={() => (ms.selectedId = null)}
						class="absolute top-2 right-2 flex size-8 items-center justify-center rounded-full text-fg-3 hover:bg-subtle"
						aria-label={t('common.close')}
					>
						<Icon name="x" size={16} />
					</button>
					<div class="pr-6">{@render buildingDetail(selected)}</div>
				</div>
			{/if}
		</div>

		<!-- 모바일: 선택한 건물 카드 (지도 바로 아래) -->
		{#if selected}
			<div class="relative border-b border-line bg-surface px-4 pt-4 pb-4 md:hidden">
				<button
					type="button"
					onclick={() => (ms.selectedId = null)}
					class="absolute top-2 right-2 flex size-8 items-center justify-center rounded-full text-fg-3 hover:bg-subtle"
					aria-label={t('common.close')}
				>
					<Icon name="x" size={16} />
				</button>
				<div class="pr-6">{@render buildingDetail(selected)}</div>
			</div>
		{/if}

		<!-- 건물 목록 -->
		<aside class="flex min-h-0 flex-col md:order-1 md:w-80 md:shrink-0 xl:w-96">
			<!-- 캠퍼스 전체 소식 (축제 등, 특정 건물과 연결되지 않은 것) -->
			{#if ms.campusAlerts.length}
				<section class="px-4 pt-4 md:px-0 md:pt-0 md:pb-4" aria-labelledby="campus-news">
					<h2 id="campus-news" class="flex items-baseline gap-2 text-[15px] font-bold">
						{t('map.campusNews')}
						<span class="text-[12px] font-normal text-fg-3">{t('map.alertSource')}</span>
					</h2>
					<ul class="mt-2 space-y-1.5">
						{#each ms.campusAlerts.slice(0, 3) as a, i (alertKey(a, i))}
							<li>{@render alertRow(a, t('map.wholeCampus'))}</li>
						{/each}
					</ul>
				</section>
			{/if}
			<div class="flex items-center justify-between px-4 pt-4 pb-2 md:px-0 md:pt-0">
				<h2 class="text-[15px] font-bold">
					{t('map.buildings')} <span class="font-medium text-fg-3 tabular">{visible.length}</span>
				</h2>
				<Segmented
					label={t('map.filter')}
					bind:value={ms.filter}
					options={[
						{ value: 'all', label: t('common.all') },
						{ value: 'followed', label: t('map.following') }
					]}
				/>
			</div>

			<div class="px-4 pb-3 md:px-0">
				<input
					type="search"
					bind:value={ms.query}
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
				bind:this={listEl}
				class="min-h-0 flex-1 pb-6 md:overflow-y-auto md:rounded-2xl md:border md:border-line md:bg-surface md:pb-0"
			>
				{#if ms.buildings === null}
					<div class="space-y-4 p-4">
						{#each { length: 6 }, i (i)}<Skeleton class="h-10 w-full" />{/each}
					</div>
				{:else if visible.length === 0}
					<p class="px-4 py-12 text-center text-[13.5px] text-fg-3">
						{ms.filter === 'followed' && !ms.query ? t('map.noFollowed') : t('map.noBuildings')}
					</p>
				{:else}
					<ul class="divide-y divide-line border-y border-line bg-surface md:border-0">
						{#each visible as b (b.id)}
							{@const count = b.noticeCount ?? 0}
							<li>
								<div
									data-building={b.id}
									role="button"
									tabindex="0"
									aria-pressed={ms.selectedId === b.id}
									onclick={() => pick(b.id)}
									onkeydown={(e) => (e.key === 'Enter' || e.key === ' ') && pick(b.id)}
									class="flex cursor-pointer items-center gap-3 px-4 py-3 transition-colors md:px-5
										{ms.selectedId === b.id ? 'bg-brand-soft' : 'hover:bg-subtle/60'}"
								>
									<div class="min-w-0 flex-1">
										<p class="flex items-center gap-1.5 text-[14.5px] font-semibold">
											<span class="truncate">{name(b)}</span>
											{#each currentKinds(alertsOf(b)) as kind (kind)}
												{@render alertChip(kind)}
											{/each}
										</p>
										<p class="mt-0.5 text-[12.5px] text-fg-3">
											{subtitle(b) ?? t(`map.category.${b.category}`)}{#if count}<span class="mx-1"
													>·</span
												>{t('map.noticeCount', { n: count })}{/if}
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
