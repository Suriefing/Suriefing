<script lang="ts">
	/*
	 * 홈의 '알림 켜기' 안내 — 로그인했지만 이 기기에서 알림이 꺼져 있을 때.
	 * 닫으면 2주 동안 다시 띄우지 않는다. iPhone 사파리(홈 화면 미설치)는 알림을 못 받으므로 설치 안내로 바꾼다
	 */
	import { t } from '#lib/i18n/index.svelte.ts';
	import { rise } from '#lib/motion.ts';
	import { app } from '#lib/stores/app.svelte.ts';
	import { notify } from '#lib/stores/notify.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';
	import Icon from './Icon.svelte';

	// 로그인 상태가 정해지면 이 기기의 권한·구독을 확인한다
	$effect(() => {
		if (session.authed) notify.refresh();
	});

	const iosInstall = $derived(
		session.authed &&
			notify.permission === 'unsupported' &&
			app.isIOS &&
			!app.standalone &&
			Date.now() - notify.dismissedAt > 14 * 86_400_000
	);
	const show = $derived(notify.shouldPrompt || iosInstall);

	async function enable() {
		try {
			await notify.enable();
			toast.show(t('my.notifyEnabled'));
		} catch {
			toast.show(notify.permission === 'denied' ? t('my.notifyDenied') : t('my.notifyFailed'));
		}
	}
</script>

{#if show}
	<section
		in:rise
		class="relative mt-4 rounded-2xl border border-line bg-surface px-4 py-4 md:px-5"
		aria-labelledby="notify-prompt-title"
	>
		<p id="notify-prompt-title" class="flex items-center gap-2 pr-8 text-[14.5px] font-semibold">
			<span class="size-1.5 shrink-0 rounded-full bg-accent" aria-hidden="true"></span>
			{iosInstall ? t('notifyPrompt.iosTitle') : t('notifyPrompt.title')}
		</p>
		<p class="mt-1 pr-2 text-[13px] leading-relaxed text-fg-3">
			{iosInstall ? t('notifyPrompt.iosBody') : t('notifyPrompt.body')}
		</p>
		{#if !iosInstall}
			<button
				type="button"
				onclick={enable}
				disabled={notify.busy}
				class="mt-3 h-9 rounded-full bg-brand px-4 text-[13.5px] font-semibold text-on-brand hover:bg-brand-hover disabled:opacity-60"
			>
				{t('notifyPrompt.enable')}
			</button>
		{/if}
		<button
			type="button"
			onclick={() => notify.dismissPrompt()}
			class="absolute top-2.5 right-2.5 flex size-8 items-center justify-center rounded-full text-fg-3 hover:bg-subtle hover:text-fg-2"
			aria-label={t('notifyPrompt.dismiss')}
		>
			<Icon name="x" size={16} />
		</button>
	</section>
{/if}
