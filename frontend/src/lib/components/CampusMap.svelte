<script lang="ts">
	import 'leaflet/dist/leaflet.css';
	import { onMount } from 'svelte';
	import type { Map as LeafletMap, Marker } from 'leaflet';
	import { buildingName } from '#lib/campus.ts';
	import type { AlertKind, Building, Language } from '#lib/types.ts';
	import type { MapView } from '#lib/stores/map.svelte.ts';

	interface Props {
		buildings: Building[];
		center: [number, number];
		lang: Language;
		selectedId: string | null;
		followed: string[];
		/**
		 * 건물 id → 소식 표시 (글자 예: '정전·단수', 색은 가장 급한 종류).
		 * 있는 건물은 이름 옆에 표시하고 멀리서도 이름을 보여준다
		 */
		alerts?: Record<string, { label: string; kind: AlertKind }>;
		onselect: (id: string) => void;
		/**
		 * 되살릴 지도 위치 (공지를 보고 돌아왔을 때). 있으면 처음의 캠퍼스 전체 맞춤과
		 * 선택한 건물로 날아가기를 하지 않는다 — 보던 위치가 흐트러지지 않게
		 */
		initialView?: MapView | null;
		/** 지도를 옮기거나 확대할 때마다 (페이지가 저장해 뒀다가 initialView 로 돌려준다) */
		onviewchange?: (v: MapView) => void;
	}

	let {
		buildings,
		center,
		lang,
		selectedId,
		followed,
		alerts = {},
		onselect,
		initialView = null,
		onviewchange
	}: Props = $props();

	let el: HTMLDivElement;
	let map = $state<LeafletMap | null>(null);
	let zoom = $state(17);
	// 되살린 위치가 있으면 처음 맞춤은 이미 한 것으로, 선택한 건물은 이미 날아간 것으로 친다
	// svelte-ignore state_referenced_locally
	let fitted = !!initialView;
	// svelte-ignore state_referenced_locally
	let flownTo: string | null = initialView ? selectedId : null;
	let L: typeof import('leaflet') | null = null;
	// 마커 인스턴스 보관용 (반응성 불필요)
	// eslint-disable-next-line svelte/prefer-svelte-reactivity
	const markers = new Map<string, Marker>();

	function icon(b: Building) {
		const cls = [
			'sf-marker',
			b.id === selectedId ? 'is-selected' : '',
			followed.includes(b.id) ? 'is-followed' : '',
			alerts[b.id] ? 'has-alert' : ''
		].join(' ');
		const a = alerts[b.id];
		const alert = a ? `<span class="sf-alert k-${a.kind}">${a.label}</span>` : '';
		return L!.divIcon({
			className: '',
			html: `<span class="${cls}"><span class="sf-dot"></span><span class="sf-label">${buildingName(b, lang)}${alert}</span></span>`,
			iconSize: [0, 0],
			iconAnchor: [0, 0]
		});
	}

	onMount(() => {
		let disposed = false;
		import('leaflet').then((mod) => {
			if (disposed) return;
			L = mod.default ?? mod;
			const start = initialView ?? { center, zoom: 17 };
			const m = L.map(el, { zoomControl: false, attributionControl: true }).setView(
				start.center,
				start.zoom,
				{ animate: false }
			);
			zoom = start.zoom;
			L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
				maxZoom: 19,
				attribution: '&copy; OpenStreetMap'
			}).addTo(m);
			L.control.zoom({ position: 'topright' }).addTo(m);
			m.on('zoomend', () => (zoom = m.getZoom()));
			// 확대·축소 끝에도 moveend 가 불린다
			m.on('moveend', () => {
				const c = m.getCenter();
				onviewchange?.({ center: [c.lat, c.lng], zoom: m.getZoom() });
			});
			map = m;
		});
		return () => {
			disposed = true;
			map?.remove();
			markers.clear();
		};
	});

	// 마커 동기화 (선택·팔로우 상태가 바뀌면 아이콘 갱신)
	$effect(() => {
		if (!map || !L) return;
		// 처음 건물이 들어오면 캠퍼스 전체가 보이도록 맞춘다
		if (!fitted && buildings.length) {
			fitted = true;
			fitAll(false);
		}
		const ids = new Set(buildings.map((b) => b.id));
		for (const [id, mk] of markers) {
			if (!ids.has(id)) {
				mk.remove();
				markers.delete(id);
			}
		}
		for (const b of buildings) {
			const existing = markers.get(b.id);
			if (existing) {
				existing.setIcon(icon(b));
				existing.setZIndexOffset(b.id === selectedId ? 1000 : 0);
			} else {
				const mk = L.marker([b.lat, b.lng], {
					icon: icon(b),
					keyboard: true,
					title: buildingName(b, lang)
				})
					.on('click', () => onselect(b.id))
					.addTo(map);
				markers.set(b.id, mk);
			}
		}
	});

	// 선택한 건물로 이동
	$effect(() => {
		if (!selectedId) {
			flownTo = null;
			return;
		}
		// 같은 건물로 다시 날아가지 않는다 (건물 목록을 새로 받았을 때, 되살린 선택)
		if (!map || flownTo === selectedId) return;
		const b = buildings.find((x) => x.id === selectedId);
		if (!b) return;
		flownTo = selectedId;
		const z = Math.max(map.getZoom(), 18);
		// PC 미만에서는 지도 하단에 상세 카드가 떠서, 마커가 위쪽에 보이도록 중심을 내린다
		const offsetY = window.innerWidth < 1280 ? el.clientHeight * 0.22 : 0;
		const target = map.unproject(map.project([b.lat, b.lng], z).add([0, offsetY]), z);
		map.flyTo(target, z, { duration: 0.5 });
	});

	function fitAll(animate = true) {
		if (!map || !L || !buildings.length) return;
		const bounds = L.latLngBounds(buildings.map((b) => [b.lat, b.lng] as [number, number]));
		map.fitBounds(bounds, { padding: [24, 24], animate });
	}

	export function recenter() {
		fitAll();
	}
</script>

<!-- 멀리서 볼 때(줌 18 미만)는 이름표를 숨겨 겹침을 줄인다. 선택·팔로우 건물은 항상 표시 -->
<div bind:this={el} class="sf-map size-full bg-subtle" class:is-far={zoom < 18}></div>

<style>
	.sf-map :global(.leaflet-control-attribution) {
		font-size: 10px;
		background: color-mix(in srgb, var(--surface) 80%, transparent);
		color: var(--fg-3);
	}
	.sf-map :global(.leaflet-control-attribution a) {
		color: var(--fg-2);
	}
	/* 줌 버튼은 오른쪽 위 '전체 보기' 버튼 아래에 둔다 */
	.sf-map :global(.leaflet-top.leaflet-right) {
		top: 52px;
	}
	/* 모바일은 핀치 줌 — 버튼은 상세 카드와 겹치므로 숨긴다 */
	@media (max-width: 767px) {
		.sf-map :global(.leaflet-control-zoom) {
			display: none;
		}
	}
	.sf-map :global(.leaflet-control-zoom) {
		border: 1px solid var(--line);
		border-radius: 12px;
		overflow: hidden;
		box-shadow: none;
	}
	.sf-map :global(.leaflet-control-zoom a) {
		background: var(--surface);
		color: var(--fg-2);
		border-color: var(--line);
		width: 36px;
		height: 36px;
		line-height: 36px;
	}

	/* 마커 */
	.sf-map :global(.sf-marker) {
		position: absolute;
		transform: translate(-50%, -50%);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 4px;
		cursor: pointer;
		font-family: var(--font-sans);
	}
	.sf-map :global(.sf-dot) {
		width: 14px;
		height: 14px;
		border-radius: 999px;
		background: #1a2b4c;
		border: 3px solid #fff;
		box-shadow: 0 1px 4px rgb(0 0 0 / 0.25);
		transition: transform 0.15s;
	}
	.sf-map :global(.sf-label) {
		white-space: nowrap;
		font-size: 12px;
		font-weight: 600;
		color: #1a2b4c;
		background: rgb(255 255 255 / 0.92);
		padding: 2px 7px;
		border-radius: 6px;
		box-shadow: 0 1px 3px rgb(0 0 0 / 0.12);
	}
	/* 소식(정전·단수 등)이 있는 건물: 이름 옆 하늘색 표시, 멀리서도 이름을 보여준다 */
	.sf-map :global(.sf-alert) {
		margin-left: 5px;
		padding: 0 5px;
		border-radius: 4px;
		background: #12b8d6;
		color: #062a33;
		font-size: 10.5px;
		font-weight: 700;
	}
	/* 종류별 마커 색 (칩 색과 같은 계열을 진하게 — 지도 위에서 잘 보이게) */
	.sf-map :global(.sf-alert.k-power) {
		background: #f59e0b;
		color: #3b2300;
	}
	.sf-map :global(.sf-alert.k-water) {
		background: #3b82f6;
		color: #fff;
	}
	.sf-map :global(.sf-alert.k-network) {
		background: #8b5cf6;
		color: #fff;
	}
	.sf-map :global(.sf-alert.k-construction) {
		background: #f97316;
		color: #fff;
	}
	.sf-map :global(.sf-alert.k-event) {
		background: #22c55e;
		color: #052e16;
	}
	.sf-map :global(.sf-alert.k-open) {
		background: #12b8d6;
		color: #062a33;
	}
	.sf-map.is-far :global(.sf-marker:not(.is-selected, .is-followed, .has-alert) .sf-label) {
		display: none;
	}
	.sf-map :global(.sf-marker.is-followed .sf-dot) {
		background: #12b8d6;
	}
	.sf-map :global(.sf-marker.is-selected .sf-dot) {
		transform: scale(1.35);
	}
	.sf-map :global(.sf-marker.is-selected .sf-label) {
		background: #1a2b4c;
		color: #fff;
	}

	/* 다크 모드: 타일을 어둡게 */
	:global(:root[data-theme='dark']) .sf-map :global(.leaflet-tile-pane) {
		filter: invert(1) hue-rotate(180deg) brightness(0.9) contrast(0.85) saturate(0.6);
	}
	@media (prefers-color-scheme: dark) {
		:global(:root:not([data-theme='light'])) .sf-map :global(.leaflet-tile-pane) {
			filter: invert(1) hue-rotate(180deg) brightness(0.9) contrast(0.85) saturate(0.6);
		}
	}
</style>
