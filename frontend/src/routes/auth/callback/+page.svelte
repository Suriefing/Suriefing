<script lang="ts">
	/*
	 * 카카오를 거쳐 백엔드가 돌려보내는 주소
	 *  - 로그인: /auth/callback#token=JWT  (실패 시 ?error=사유)
	 *  - 탈퇴:   /auth/callback?withdrawn=1  (실패 시 ?error=사유&intent=withdraw)
	 * 토큰을 저장하고 주소창에서 지운 뒤, 로그인 전에 보던 페이지(없으면 홈)로 보낸다.
	 */
	import { onMount } from 'svelte';
	import Seo from '#lib/components/Seo.svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { clearToken, setToken } from '#lib/api/auth.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import { forgetDevicePush } from '#lib/push.ts';
	import { takeReturn } from '#lib/return-to.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';

	onMount(async () => {
		const token = new URLSearchParams(location.hash.slice(1)).get('token');
		const query = new URLSearchParams(location.search);
		const error = query.get('error');
		// 토큰이 주소 기록에 남지 않게 바로 지운다
		history.replaceState(null, '', location.pathname);

		if (query.get('withdrawn')) {
			// 서버 쪽 계정·알림 구독은 이미 삭제됐다. 이 기기의 구독과 토큰만 정리한다
			await forgetDevicePush();
			clearToken();
			session.expire();
			toast.show(t('my.withdrawn'));
			await goto(resolve('/'), { replace: true });
			return;
		}
		if (query.get('intent') === 'withdraw') {
			toast.show(error === 'account_mismatch' ? t('my.withdrawMismatch') : t('my.withdrawFailed'));
			await goto(resolve('/my'), { replace: true });
			return;
		}

		if (token) {
			setToken(token);
			await session.load();
			if (!session.authed) toast.show(t('auth.failed'));
			const back = session.authed ? takeReturn() : null;
			// eslint-disable-next-line svelte/no-navigation-without-resolve -- takeReturn 은 같은 사이트 경로만 돌려준다
			await goto(back ?? resolve('/'), { replace: true });
			return;
		}
		toast.show(
			error === 'cancelled' || error === 'access_denied' ? t('auth.cancelled') : t('auth.failed')
		);
		await goto(resolve('/login'), { replace: true });
	});
</script>

<Seo title={`${t('auth.signingIn')} | Suriefing`} />

<p class="flex min-h-dvh items-center justify-center text-[14px] text-fg-3">
	{t('auth.signingIn')}
</p>
