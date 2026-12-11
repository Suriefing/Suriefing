<script lang="ts" generics="T extends string">
	/*
	 * 세그먼트 버튼(라디오 그룹). 선택 표시(흰 알약)가 고른 항목으로 미끄러져 옮겨 간다.
	 * 알약 위치·너비는 버튼을 재서 정한다 — 글자(언어)·화면 폭이 바뀌면 ResizeObserver 로 다시 잰다
	 */
	interface Props {
		options: { value: T; label: string }[];
		value: T;
		label: string;
		size?: 'sm' | 'md';
	}

	let { options, value = $bindable(), label, size = 'sm' }: Props = $props();

	let group: HTMLDivElement;
	const buttons: HTMLButtonElement[] = $state([]);
	let pill = $state<{ x: number; w: number } | null>(null);
	/** 처음 자리 잡을 때는 미끄러지지 않게, 그 뒤부터 애니메이션 */
	let animate = $state(false);

	function measure() {
		const b = buttons[options.findIndex((o) => o.value === value)];
		pill = b ? { x: b.offsetLeft, w: b.offsetWidth } : null;
	}

	$effect(() => {
		void value;
		void options;
		measure();
	});

	$effect(() => {
		const ro = new ResizeObserver(() => measure());
		ro.observe(group);
		for (const b of buttons) if (b) ro.observe(b);
		const id = requestAnimationFrame(() => (animate = true));
		return () => {
			ro.disconnect();
			cancelAnimationFrame(id);
		};
	});
</script>

<div
	bind:this={group}
	role="radiogroup"
	aria-label={label}
	class="relative inline-flex rounded-lg bg-subtle p-0.5 {size === 'sm'
		? 'text-[13px]'
		: 'text-sm'}"
>
	{#if pill}
		<span
			aria-hidden="true"
			class="absolute top-0.5 bottom-0.5 left-0 rounded-md bg-surface shadow-sm {animate
				? 'transition-[transform,width] duration-200 ease-out motion-reduce:transition-none'
				: ''}"
			style="width: {pill.w}px; transform: translateX({pill.x}px)"
		></span>
	{/if}
	{#each options as opt, i (opt.value)}
		<button
			bind:this={buttons[i]}
			type="button"
			role="radio"
			aria-checked={value === opt.value}
			onclick={() => (value = opt.value)}
			class="relative rounded-md font-medium transition-colors {size === 'sm'
				? 'px-2.5 py-1'
				: 'px-3.5 py-1.5'}
				{value === opt.value ? 'text-fg' : 'text-fg-3 hover:text-fg-2'}"
		>
			{opt.label}
		</button>
	{/each}
</div>
