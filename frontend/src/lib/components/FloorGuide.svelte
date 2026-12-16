<script lang="ts">
	import { tick } from 'svelte';
	import { buildingName } from '#lib/campus.ts';
	import {
		loadFloors,
		PLAN_WIDTH_PX,
		type BuildingFloors,
		type Floor,
		type Room
	} from '#lib/floors.ts';
	import { layoutLabels, type Placed } from '#lib/label-layout.ts';
	import { i18n, t } from '#lib/i18n/index.svelte.ts';
	import type { Building } from '#lib/types.ts';
	import Icon from './Icon.svelte';
	import Skeleton from './Skeleton.svelte';

	interface Props {
		/** 열 건물 (null 이면 닫힘) */
		building: Building | null;
		onclose: () => void;
	}

	let { building, onclose }: Props = $props();

	let dialog: HTMLDialogElement;
	let planScroller = $state<HTMLDivElement>();
	let data = $state<BuildingFloors | null>(null);
	let failed = $state(false);
	let floorIndex = $state(0);
	let selected = $state<string | null>(null);
	let query = $state('');
	/**
	 * 도면을 폭 960px 로 줄였을 때의 높이 (핀 세로 위치 계산용). 원본 좌표가 960폭 화면 기준이라
	 * 폭이 960 이 아닌 도면(미래혁신관)은 naturalHeight 를 그대로 쓰면 핀이 위로 쏠린다
	 */
	let planHeight = $state(0);
	let planBox = $state<HTMLDivElement>();
	/** 겹침을 피해 다시 잡은 라벨 위치(px). 계산 전에는 라벨을 숨긴다 */
	let placements = $state<Record<string, Placed> | null>(null);

	// 열기·닫기 + 데이터 로드
	$effect(() => {
		const b = building;
		if (!b) {
			if (dialog.open) dialog.close();
			return;
		}
		data = null;
		failed = false;
		selected = null;
		placements = null;
		planHeight = 0;
		query = '';
		if (!dialog.open) {
			dialog.showModal();
			dialog.focus();
		}
		let stale = false;
		loadFloors(b.id)
			?.then((d) => {
				if (stale) return;
				data = d;
				// 1층(없으면 첫 층)부터 보여준다
				const first = d.floors.findIndex((f) => f.short === '1F');
				floorIndex = first >= 0 ? first : 0;
			})
			.catch(() => !stale && (failed = true));
		return () => (stale = true);
	});

	const floor = $derived<Floor | null>(data?.floors[floorIndex] ?? null);
	const roomByCode = $derived(new Map(floor?.rooms.map((r) => [r.code, r]) ?? []));

	/** 건물 전체에서 호실 검색 */
	const results = $derived.by(() => {
		const q = query.trim().toLowerCase().replace(/\s/g, '');
		if (!q || !data) return null;
		return data.floors.flatMap((f, i) =>
			f.rooms
				.filter((r) => (r.no + r.name).toLowerCase().replace(/\s/g, '').includes(q))
				.map((r) => ({ floorIndex: i, floor: f, room: r }))
		);
	});

	function selectFloor(i: number) {
		// 같은 층을 다시 누르면 그대로 (도면이 다시 로드되지 않아 planHeight 를 비우면 라벨이 사라진다)
		if (i === floorIndex) return;
		floorIndex = i;
		selected = null;
		planHeight = 0;
		placements = null;
	}

	async function selectRoom(code: string, fromPlan = false) {
		selected = selected === code ? null : code;
		if (!selected) return;
		await tick();
		const target = fromPlan
			? document.getElementById(`room-${code}`)
			: planScroller?.querySelector<HTMLElement>(`[data-pin="${code}"]`);
		target?.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });
	}

	/** 라벨 실제 크기를 재서 겹치지 않게 배치 */
	function relayout() {
		if (!planBox || !floor || !planHeight) return;
		const width = planBox.clientWidth;
		const height = planBox.clientHeight;
		const pinsByCode = new Map(floor.pins.map((p) => [p.code, p]));
		const boxes = [...planBox.querySelectorAll<HTMLElement>('[data-pin]')].flatMap((el) => {
			const pin = pinsByCode.get(el.dataset.pin!);
			if (!pin) return [];
			return [
				{
					id: pin.code,
					x: pin.x * width,
					y: (pin.y / planHeight) * height,
					w: el.offsetWidth,
					h: el.offsetHeight
				}
			];
		});
		placements = layoutLabels(boxes, { width, height });
	}

	// 층이 바뀌거나 도면이 로드되면, 그리고 도면 크기가 바뀔 때마다 다시 배치
	$effect(() => {
		if (!planBox || !floor || !planHeight) return;
		tick().then(relayout);
		const ro = new ResizeObserver(() => relayout());
		ro.observe(planBox);
		return () => ro.disconnect();
	});

	async function openResult(r: { floorIndex: number; room: Room }) {
		query = '';
		if (floorIndex !== r.floorIndex) selectFloor(r.floorIndex);
		await tick();
		selectRoom(r.room.code);
	}
</script>

<dialog
	bind:this={dialog}
	onclose={() => building && onclose()}
	aria-labelledby="floor-guide-title"
	tabindex="-1"
	class="floor-guide m-0 h-dvh max-h-none w-full max-w-none bg-canvas p-0 text-fg outline-none md:m-auto md:h-[88dvh] md:max-w-5xl md:rounded-3xl"
>
	{#if building}
		<div class="flex h-full flex-col">
			<!-- 헤더 -->
			<header class="shrink-0 border-b border-line bg-surface pt-safe">
				<div class="flex items-start gap-3 px-4 pt-4 md:px-6 md:pt-5">
					<div class="min-w-0 flex-1">
						<p class="text-[12.5px] text-fg-3">{t('floors.title')}</p>
						<h2
							id="floor-guide-title"
							class="mt-0.5 text-[19px] leading-snug font-bold tracking-tight"
						>
							{buildingName(building, i18n.lang)}
						</h2>
						{#if data}
							<p class="mt-0.5 text-[13px] text-fg-2 tabular">
								{t('floors.summary', { f: data.floors.length, r: data.roomCount })}
							</p>
						{/if}
					</div>
					<button
						type="button"
						onclick={onclose}
						class="-mr-1 flex size-10 shrink-0 items-center justify-center rounded-full text-fg-2 hover:bg-subtle"
						aria-label={t('common.close')}
					>
						<Icon name="x" size={20} />
					</button>
				</div>

				<div class="px-4 pt-3 md:px-6">
					<input
						type="search"
						bind:value={query}
						placeholder={t('floors.search')}
						aria-label={t('floors.search')}
						class="h-10 w-full rounded-xl border border-line bg-canvas px-3.5 text-[14px] placeholder:text-fg-3 focus:border-fg-3 focus:outline-none"
					/>
				</div>

				<!-- 층 탭 -->
				{#if data && !results}
					<div
						class="flex [scrollbar-width:none] gap-1 overflow-x-auto px-4 pt-3 pb-3 md:px-6"
						role="tablist"
						aria-label={t('floors.title')}
					>
						{#each data.floors as f, i (f.name)}
							<button
								type="button"
								role="tab"
								aria-selected={i === floorIndex}
								onclick={() => selectFloor(i)}
								class="h-8 min-w-11 shrink-0 rounded-lg px-2.5 text-[13.5px] font-semibold tabular transition-colors
									{i === floorIndex ? 'bg-brand text-on-brand' : 'text-fg-2 hover:bg-subtle'}"
							>
								{f.short}
							</button>
						{/each}
					</div>
				{:else}
					<div class="h-3"></div>
				{/if}
			</header>

			<!-- 본문 -->
			<div class="min-h-0 flex-1 overflow-y-auto md:flex md:overflow-hidden">
				{#if failed}
					<p class="px-6 py-20 text-center text-[14px] text-fg-3">{t('floors.loadFailed')}</p>
				{:else if !data}
					<div class="space-y-3 p-6">
						<Skeleton class="h-64 w-full rounded-2xl" />
						<Skeleton class="h-4 w-40" />
					</div>
				{:else if results}
					<!-- 검색 결과 -->
					<div class="w-full md:overflow-y-auto">
						{#if results.length}
							<ul class="divide-y divide-line">
								{#each results as r (`${r.floorIndex}-${r.room.code}`)}
									<li>
										<button
											type="button"
											onclick={() => openResult(r)}
											class="flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-subtle/60 md:px-6"
										>
											<span class="w-10 shrink-0 text-[13px] font-semibold text-fg-3 tabular"
												>{r.floor.short}</span
											>
											<span class="w-12 shrink-0 text-[14px] text-fg-2 tabular">{r.room.no}</span>
											<span class="min-w-0 flex-1 truncate text-[14.5px] font-medium"
												>{r.room.name}</span
											>
											<Icon name="chevron-right" size={16} class="text-fg-3" />
										</button>
									</li>
								{/each}
							</ul>
						{:else}
							<p class="px-6 py-16 text-center text-[14px] text-fg-3">{t('floors.noResults')}</p>
						{/if}
					</div>
				{:else if floor}
					<!-- 도면 -->
					<div class="shrink-0 p-4 md:min-w-0 md:flex-1 md:overflow-auto md:p-6">
						{#if floor.image}
							<div
								bind:this={planScroller}
								class="overflow-x-auto rounded-2xl border border-line bg-white md:overflow-visible"
							>
								<div bind:this={planBox} class="plan relative min-w-[760px] md:min-w-0">
									<img
										src={floor.image}
										alt={t('floors.planAlt', { name: floor.name })}
										class="block w-full select-none"
										draggable="false"
										onload={(e) => {
											const img = e.currentTarget as HTMLImageElement;
											planHeight = img.naturalHeight * (PLAN_WIDTH_PX / img.naturalWidth);
										}}
									/>
									{#if planHeight}
										{#each floor.pins as p (p.code)}
											{@const room = roomByCode.get(p.code)}
											{#if room}
												<button
													type="button"
													data-pin={p.code}
													onclick={() => selectRoom(p.code, true)}
													style={placements?.[p.code]
														? `left:${placements[p.code].left}px; top:${placements[p.code].top}px`
														: `left:${p.x * 100}%; top:${(p.y / planHeight) * 100}%`}
													class:invisible={!placements}
													class="pin absolute rounded-md border px-1.5 py-px text-[10.5px] leading-4 whitespace-nowrap shadow-sm transition-colors hover:z-20
														{selected === p.code
														? 'z-10 border-navy bg-navy text-white'
														: 'border-[#cfd6e1] bg-white/95 text-[#1a2b4c] hover:border-[#1a2b4c]'}"
													aria-label="{room.no} {room.name}"
												>
													<!-- 호실 번호 + 이름. 겹치면 relayout() 이 가까운 빈자리로 비켜 놓는다 -->
													<span class="font-bold tabular">{room.no}</span>&nbsp;<span
														class="font-medium">{room.name}</span
													>
												</button>
											{/if}
										{/each}
									{/if}
								</div>
							</div>
						{:else}
							<p
								class="rounded-2xl border border-dashed border-line py-16 text-center text-[14px] text-fg-3"
							>
								{t('floors.noPlan')}
							</p>
						{/if}
						<p class="mt-2 text-[11px] text-fg-3">{t('floors.source')}</p>
					</div>

					<!-- 호실 목록 -->
					<aside
						class="border-t border-line bg-surface md:w-80 md:shrink-0 md:overflow-y-auto md:border-t-0 md:border-l"
					>
						<h3 class="px-4 pt-4 pb-2 text-[13px] font-semibold text-fg-3 md:px-5">
							{floor.short} · {t('floors.rooms', { n: floor.rooms.length })}
						</h3>
						{#if floor.rooms.length}
							<ul class="pb-6">
								{#each floor.rooms as r (r.code)}
									<li>
										<button
											id="room-{r.code}"
											type="button"
											onclick={() => selectRoom(r.code)}
											aria-pressed={selected === r.code}
											class="flex w-full items-center gap-3 px-4 py-2.5 text-left transition-colors md:px-5
												{selected === r.code ? 'bg-brand-soft' : 'hover:bg-subtle/60'}"
										>
											<span class="w-11 shrink-0 text-[13.5px] text-fg-3 tabular">{r.no}</span>
											<span class="min-w-0 flex-1 text-[14.5px]">{r.name}</span>
										</button>
									</li>
								{/each}
							</ul>
						{:else}
							<p class="px-5 pb-6 text-[13.5px] text-fg-3">{t('floors.noRooms')}</p>
						{/if}
					</aside>
				{/if}
			</div>
		</div>
	{/if}
</dialog>

<style>
	.floor-guide::backdrop {
		background: rgb(12 19 34 / 0.45);
	}
	.floor-guide[open] {
		animation: floor-in 0.2s ease-out;
	}
	@keyframes floor-in {
		from {
			transform: translateY(12px);
			opacity: 0;
		}
	}
	/* 다크 모드에서도 도면은 흰 바탕 그대로 (선이 가늘어 반전하면 읽기 어려움) */
</style>
