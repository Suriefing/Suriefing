<script lang="ts">
	/*
	 * 스위치가 있는 설정 한 줄 — 줄 전체(제목·설명 포함)가 눌리는 영역이다.
	 * 바깥 목록이 divide-y 로 줄을 나누므로 여기선 안쪽 여백만 준다 (pad 로 조절)
	 */
	interface Props {
		checked: boolean;
		label: string;
		hint?: string;
		disabled?: boolean;
		pad?: string;
		onchange?: (checked: boolean) => void;
	}

	let {
		checked = $bindable(),
		label,
		hint,
		disabled = false,
		pad = 'px-4 py-3.5',
		onchange
	}: Props = $props();
</script>

<button
	type="button"
	role="switch"
	aria-checked={checked}
	{disabled}
	onclick={() => {
		checked = !checked;
		onchange?.(checked);
	}}
	class="group flex w-full items-center justify-between gap-4 text-left transition-colors enabled:hover:bg-subtle/60 {pad}"
>
	<span class="min-w-0">
		<span class="block text-[14.5px] font-medium">{label}</span>
		{#if hint}<span class="block text-[12.5px] text-fg-3">{hint}</span>{/if}
	</span>
	<span
		aria-hidden="true"
		class="relative h-7 w-12 shrink-0 rounded-full transition-colors group-disabled:opacity-40
			{checked ? 'bg-brand' : 'bg-line-strong'}"
	>
		<span
			class="absolute top-0.5 left-0.5 size-6 rounded-full bg-surface shadow-sm transition-transform motion-reduce:transition-none
				{checked ? 'translate-x-5' : ''}"
		></span>
	</span>
</button>
