<script lang="ts">
	import { goto } from '$app/navigation';
	import { asset, resolve } from '$app/paths';
	import ConsentText from '#lib/components/ConsentText.svelte';
	import KakaoButton from '#lib/components/KakaoButton.svelte';
	import { session } from '#lib/stores/session.svelte.ts';
	import { PUBLIC_DEV_LOGIN } from '$app/env/public';
	import { t } from '#lib/i18n/index.svelte.ts';

	$effect(() => {
		if (session.status === 'authed') goto(resolve('/'), { replace: true });
	});

	const FEATURES = [
		['login.f1', 'login.f1d'],
		['login.f2', 'login.f2d'],
		['login.f3', 'login.f3d']
	] as const;
</script>

<svelte:head>
	<title>{t('common.login')} — Suriefing</title>
</svelte:head>

<div class="flex min-h-[calc(100dvh-4rem)] items-center justify-center px-5 py-12 md:min-h-dvh">
	<div class="w-full max-w-sm">
		<img src={asset('logo.svg')} alt="" width="56" height="56" class="size-14" />
		<h1 class="mt-6 text-[28px] leading-tight font-bold tracking-tight whitespace-pre-line">
			{t('login.title')}
		</h1>
		<p class="mt-3 text-[15px] text-fg-2">{t('login.subtitle')}</p>

		<ul class="mt-8 space-y-4">
			{#each FEATURES as [title, desc] (title)}
				<li class="flex gap-3">
					<span class="mt-2 size-1.5 shrink-0 rounded-full bg-accent"></span>
					<div>
						<p class="text-[15px] font-semibold">{t(title)}</p>
						<p class="text-[13.5px] text-fg-3">{t(desc)}</p>
					</div>
				</li>
			{/each}
		</ul>

		<KakaoButton class="mt-10" />
		<ConsentText class="mt-3 text-center" />
		{#if PUBLIC_DEV_LOGIN}
			<button
				type="button"
				onclick={() => session.devLogin()}
				class="mt-2 flex h-11 w-full items-center justify-center rounded-xl border border-dashed border-line-strong text-[13.5px] font-medium text-fg-3 hover:text-fg-2"
			>
				{t('login.dev')}
			</button>
		{/if}
		<a
			href={resolve('/')}
			class="mt-3 flex h-12 items-center justify-center rounded-xl text-[14.5px] font-medium text-fg-3 hover:text-fg-2"
		>
			{t('login.browse')}
		</a>
	</div>
</div>
