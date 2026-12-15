<script lang="ts" module>
	/* 선 아이콘 최소 세트 (24×24, stroke). 장식용 아이콘은 추가하지 않는다. */
	const PATHS = {
		home: '<path d="M4 10.2 12 4l8 6.2V19a1 1 0 0 1-1 1h-4.5v-5.5h-5V20H5a1 1 0 0 1-1-1z"/>',
		meal: '<path d="M7 3v7.5M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 10.5V21"/><path d="M18 21V3c-2.2 0-3.5 2.4-3.5 6v4.5H18"/>',
		calendar:
			'<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M8 3v4M16 3v4M3.5 10h17"/>',
		map: '<path d="M12 21s-6.5-5.4-6.5-11a6.5 6.5 0 0 1 13 0c0 5.6-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.3"/>',
		user: '<circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
		'chevron-right': '<path d="m9.5 6 6 6-6 6"/>',
		'chevron-left': '<path d="m14.5 6-6 6 6 6"/>',
		'chevron-down': '<path d="m6 9.5 6 6 6-6"/>',
		'arrow-left': '<path d="M19 12H5M11 18l-6-6 6-6"/>',
		'arrow-right': '<path d="M5 12h14M13 6l6 6-6 6"/>',
		plus: '<path d="M12 5v14M5 12h14"/>',
		star: '<path d="m12 3.6 2.6 5.3 5.8.85-4.2 4.1 1 5.8L12 16.9l-5.2 2.75 1-5.8-4.2-4.1 5.8-.85z"/>',
		filter:
			'<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
		search: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
		check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
		x: '<path d="M6 6l12 12M18 6 6 18"/>',
		external:
			'<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
		bell: '<path d="M6 9.5a6 6 0 0 1 12 0c0 5.5 2 7.5 2 7.5H4s2-2 2-7.5"/><path d="M10.3 20a2 2 0 0 0 3.4 0"/>',
		logout:
			'<path d="M9.5 20H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h3.5"/><path d="m15.5 16.5 4.5-4.5-4.5-4.5M20 12H9.5"/>',
		download: '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5"/><path d="M5 20h14"/>',
		locate:
			'<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2.5V5M12 19v2.5M2.5 12H5M19 12h2.5"/>'
	} as const;

	export type IconName = keyof typeof PATHS;
</script>

<script lang="ts">
	interface Props {
		name: IconName;
		size?: number;
		stroke?: number;
		class?: string;
	}

	let { name, size = 20, stroke = 1.75, class: className = '' }: Props = $props();
</script>

<svg
	width={size}
	height={size}
	viewBox="0 0 24 24"
	fill="none"
	stroke="currentColor"
	stroke-width={stroke}
	stroke-linecap="round"
	stroke-linejoin="round"
	aria-hidden="true"
	class="shrink-0 {className}"
>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- 위의 고정 상수만 사용 -->
	{@html PATHS[name]}
</svg>
