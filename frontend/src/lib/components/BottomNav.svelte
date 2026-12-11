<script lang="ts">
	// 모바일 전용 하단 탭 바 — 바탕(canvas)색으로 칠해 상단 바·시스템 내비게이션 바(theme-color)와 색을 맞춘다
	import { page } from '$app/state';
	import { resolve } from '$app/paths';
	import Icon from './Icon.svelte';
	import { NAV_ITEMS, isActive } from './nav.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
</script>

<nav
	style="view-transition-name: bottom-nav"
	class="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-canvas/90 pb-safe backdrop-blur-xl md:hidden"
	aria-label={t('nav.main')}
>
	<ul class="mx-auto flex h-16 max-w-lg">
		{#each NAV_ITEMS as item (item.href)}
			{@const active = isActive(item.href, page.url.pathname)}
			<li class="flex-1">
				<a
					href={resolve(item.href)}
					aria-current={active ? 'page' : undefined}
					class="flex h-full flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors
						{active ? 'text-fg' : 'text-fg-3'}"
				>
					<Icon name={item.icon} size={23} stroke={active ? 2.1 : 1.6} />
					{t(item.label)}
				</a>
			</li>
		{/each}
	</ul>
</nav>
