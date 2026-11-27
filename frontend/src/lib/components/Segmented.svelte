<script lang="ts" generics="T extends string">
	interface Props {
		options: { value: T; label: string }[];
		value: T;
		label: string;
		size?: 'sm' | 'md';
	}

	let { options, value = $bindable(), label, size = 'sm' }: Props = $props();
</script>

<div
	role="radiogroup"
	aria-label={label}
	class="inline-flex rounded-lg bg-subtle p-0.5 {size === 'sm' ? 'text-[13px]' : 'text-sm'}"
>
	{#each options as opt (opt.value)}
		<button
			type="button"
			role="radio"
			aria-checked={value === opt.value}
			onclick={() => (value = opt.value)}
			class="rounded-md font-medium transition-colors {size === 'sm'
				? 'px-2.5 py-1'
				: 'px-3.5 py-1.5'}
				{value === opt.value ? 'bg-surface text-fg shadow-sm' : 'text-fg-3 hover:text-fg-2'}"
		>
			{opt.label}
		</button>
	{/each}
</div>
