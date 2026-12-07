<script lang="ts">
	/*
	 * 카카오 로그인 후 백엔드가 돌려보내는 주소: /auth/callback#token=JWT  (실패 시 ?error=사유)
	 * 토큰을 저장하고 주소창에서 지운 뒤 홈으로 보낸다.
	 */
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { setToken } from '#lib/api/auth.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';

	onMount(async () => {
		const token = new URLSearchParams(location.hash.slice(1)).get('token');
		const error = new URLSearchParams(location.search).get('error');
		// 토큰이 주소 기록에 남지 않게 바로 지운다
		history.replaceState(null, '', location.pathname);

		if (token) {
			setToken(token);
			await session.load();
			if (!session.authed) toast.show(t('auth.failed'));
			await goto(resolve('/'), { replace: true });
			return;
		}
		toast.show(
			error === 'cancelled' || error === 'access_denied' ? t('auth.cancelled') : t('auth.failed')
		);
		await goto(resolve('/login'), { replace: true });
	});
</script>

<svelte:head>
	<title>{t('auth.signingIn')} — Suriefing</title>
</svelte:head>

<p class="flex min-h-dvh items-center justify-center text-[14px] text-fg-3">
	{t('auth.signingIn')}
</p>
