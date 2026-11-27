<script lang="ts">
	import { fly } from 'svelte/transition';
	import { toast } from '#lib/stores/toast.svelte.ts';
</script>

<div
	class="pointer-events-none fixed inset-x-0 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-50 flex flex-col items-center gap-2 px-4 md:bottom-8"
	aria-live="polite"
>
	{#each toast.items as t (t.id)}
		<div
			transition:fly={{ y: 12, duration: 180 }}
			class="pointer-events-auto flex max-w-sm items-center gap-4 rounded-xl bg-navy px-4 py-3 text-sm text-white shadow-lg shadow-black/10"
		>
			<span>{t.message}</span>
			{#if t.action}
				<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- 호출부에서 resolve 된 값 -->
				<a href={t.action.href} class="shrink-0 font-semibold text-cyan">{t.action.label}</a>
			{/if}
		</div>
	{/each}
</div>
