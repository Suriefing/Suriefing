<script lang="ts">
	// 태블릿(md): 아이콘 레일 / PC(xl): 라벨 포함 사이드바
	import { page } from '$app/state';
	import { asset, resolve } from '$app/paths';
	import Icon from './Icon.svelte';
	import { NAV_ITEMS, isActive } from './nav.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
</script>

<aside
	style="view-transition-name: sidebar"
	class="sticky top-0 hidden h-dvh w-20 shrink-0 flex-col border-r border-line bg-surface md:flex xl:w-64"
>
	<a
		href={resolve('/')}
		class="flex h-20 items-center justify-center gap-2.5 xl:justify-start xl:px-6"
		aria-label={t('nav.homeLink')}
	>
		<img src={asset('logo.svg')} alt="" width="32" height="32" class="size-8" />
		<span class="hidden text-[17px] font-bold tracking-tight text-fg xl:inline">Suriefing</span>
	</a>

	<nav class="flex flex-1 flex-col gap-1 px-3 xl:px-4" aria-label={t('nav.main')}>
		{#each NAV_ITEMS as item (item.href)}
			{@const active = isActive(item.href, page.url.pathname)}
			<a
				href={resolve(item.href)}
				aria-current={active ? 'page' : undefined}
				class="group flex flex-col items-center gap-1 rounded-xl py-2.5 text-[11px] font-medium transition-colors xl:flex-row xl:gap-3 xl:px-3 xl:text-[15px]
					{active ? 'bg-brand-soft text-fg' : 'text-fg-3 hover:bg-subtle hover:text-fg-2'}"
			>
				<Icon name={item.icon} size={22} stroke={active ? 2 : 1.75} />
				<span>{t(item.label)}</span>
			</a>
		{/each}
	</nav>

	<div class="hidden border-t border-line p-4 xl:block">
		{#if session.status === 'authed' && session.user}
			<a href={resolve('/my')} class="flex items-center gap-3 rounded-xl px-2 py-2 hover:bg-subtle">
				<span
					class="flex size-9 items-center justify-center rounded-full bg-navy text-sm font-semibold text-white"
				>
					{session.user.nickname.slice(0, 1)}
				</span>
				<span class="min-w-0">
					<span class="block truncate text-sm font-semibold">{session.user.nickname}</span>
					<span class="block truncate text-xs text-fg-3">
						{session.user.profile?.major || t('common.needLoginProfile')}
					</span>
				</span>
			</a>
		{:else if session.status === 'guest'}
			<a
				href={resolve('/login')}
				class="flex h-10 items-center justify-center rounded-xl bg-brand text-sm font-semibold text-on-brand hover:bg-brand-hover"
			>
				{t('common.login')}
			</a>
		{/if}
		<p class="mt-3 flex gap-3 px-2 text-[12px] text-fg-3">
			<a href={resolve('/terms')} class="hover:text-fg-2 hover:underline">{t('legal.terms')}</a>
			<a href={resolve('/privacy')} class="font-medium hover:text-fg-2 hover:underline"
				>{t('legal.privacy')}</a
			>
		</p>
	</div>
</aside>
