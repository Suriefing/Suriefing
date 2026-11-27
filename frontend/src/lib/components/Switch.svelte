<script lang="ts">
	interface Props {
		checked: boolean;
		label: string;
		disabled?: boolean;
		onchange?: (checked: boolean) => void;
	}

	let { checked = $bindable(), label, disabled = false, onchange }: Props = $props();
</script>

<button
	type="button"
	role="switch"
	aria-checked={checked}
	aria-label={label}
	{disabled}
	onclick={() => {
		checked = !checked;
		onchange?.(checked);
	}}
	class="relative h-7 w-12 shrink-0 rounded-full transition-colors disabled:opacity-40
		{checked ? 'bg-brand' : 'bg-line-strong'}"
>
	<span
		class="absolute top-0.5 left-0.5 size-6 rounded-full bg-surface shadow-sm transition-transform
			{checked ? 'translate-x-5' : ''}"
	></span>
</button>
