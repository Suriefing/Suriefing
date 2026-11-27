<script lang="ts">
	import type { Snippet } from 'svelte';
	import Icon from './Icon.svelte';
	import { t } from '#lib/i18n/index.svelte.ts';

	interface Props {
		title: string;
		description?: string;
		/** 뒤로가기 버튼 표시 (history back, 없으면 fallback 으로 이동) */
		back?: string;
		actions?: Snippet;
	}

	let { title, description, back, actions }: Props = $props();

	function goBack(e: MouseEvent) {
		if (history.length > 1) {
			e.preventDefault();
			history.back();
		}
	}
</script>

<header
	class="sticky top-0 z-30 border-b border-line bg-canvas/85 pt-safe backdrop-blur-xl md:static md:border-0 md:bg-transparent md:pt-0 md:backdrop-blur-none"
>
	<div class="flex h-14 items-center gap-2 px-4 md:h-auto md:px-0 md:pt-10 md:pb-6">
		{#if back}
			<!-- eslint-disable svelte/no-navigation-without-resolve -- 호출부에서 resolve 된 값 -->
			<a
				href={back}
				onclick={goBack}
				class="-ml-2 flex size-10 items-center justify-center rounded-full text-fg-2 hover:bg-subtle md:-ml-1"
				aria-label={t('nav.back')}
			>
				<Icon name="arrow-left" size={22} />
			</a>
			<!-- eslint-enable svelte/no-navigation-without-resolve -->
		{/if}
		<div class="min-w-0 flex-1">
			<h1 class="truncate text-[17px] font-bold tracking-tight md:text-[28px]">{title}</h1>
			{#if description}
				<p class="mt-1 hidden text-[15px] text-fg-2 md:block">{description}</p>
			{/if}
		</div>
		{#if actions}
			<div class="flex shrink-0 items-center gap-1">{@render actions()}</div>
		{/if}
	</div>
</header>
