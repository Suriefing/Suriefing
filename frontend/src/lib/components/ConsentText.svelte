<script lang="ts">
	/* 로그인 화면의 동의 안내: '{terms}' '{privacy}' 자리에 링크를 끼워 넣는다 (언어마다 어순이 달라 문장을 통째로 번역) */
	import { resolve } from '$app/paths';
	import { t } from '#lib/i18n/index.svelte.ts';

	let { class: className = '' }: { class?: string } = $props();

	const parts = $derived(t('legal.consent').split(/(\{terms\}|\{privacy\})/));
</script>

<p class="text-[12.5px] leading-relaxed text-fg-3 {className}">
	{#each parts as part, i (i)}
		{#if part === '{terms}'}
			<a href={resolve('/terms')} class="font-medium text-fg-2 underline underline-offset-2"
				>{t('legal.terms')}</a
			>
		{:else if part === '{privacy}'}
			<a href={resolve('/privacy')} class="font-medium text-fg-2 underline underline-offset-2"
				>{t('legal.privacy')}</a
			>
		{:else}
			{part}
		{/if}
	{/each}
</p>
