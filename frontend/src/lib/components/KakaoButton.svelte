<script lang="ts">
	// 카카오 로그인 버튼 — 카카오 디자인 가이드(컨테이너 #FEE500, 심볼 #000, 라벨 85% 검정)를 따른다
	import { page } from '$app/state';
	import { rememberReturn } from '#lib/return-to.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { t } from '#lib/i18n/index.svelte.ts';

	let { class: className = '' }: { class?: string } = $props();
</script>

<button
	type="button"
	onclick={() => {
		// 로그인 화면이 아닌 곳(마이 등)에서 눌렀다면 로그인 후 이 페이지로 돌아온다
		if (page.url.pathname !== '/login') rememberReturn(page.url.pathname + page.url.search);
		session.login();
	}}
	class="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#FEE500] text-[15px] font-semibold text-black/85 transition-[filter] hover:brightness-[0.97] {className}"
>
	<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
		<path
			fill="#000"
			d="M12 3C6.48 3 2 6.54 2 10.9c0 2.82 1.87 5.29 4.69 6.69l-.95 3.5c-.08.3.26.54.52.37l4.17-2.76c.51.06 1.04.1 1.57.1 5.52 0 10-3.54 10-7.9S17.52 3 12 3Z"
		/>
	</svg>
	{t('login.kakao')}
</button>
