<script lang="ts">
	/*
	 * 화면 맨 위 가는 로딩 표시줄. 페이지 이동 중이거나 API 요청이 진행 중일 때 보인다.
	 * 금방 끝나는 요청에 깜빡이지 않도록 150ms 이상 걸릴 때만 나타난다.
	 */
	import { navigating } from '$app/state';
	import { loading } from '#lib/stores/loading.svelte.ts';

	const busy = $derived(loading.pending > 0 || !!navigating.to);
	let visible = $state(false);

	$effect(() => {
		if (!busy) {
			visible = false;
			return;
		}
		const timer = setTimeout(() => (visible = true), 150);
		return () => clearTimeout(timer);
	});
</script>

<div
	class="top-progress pointer-events-none fixed inset-x-0 top-0 z-[60] h-0.5 overflow-hidden transition-opacity duration-300
		{visible ? 'opacity-100' : 'opacity-0'}"
	role="progressbar"
	aria-hidden={!visible}
	aria-busy={visible}
>
	<span class="bar block h-full w-1/3 rounded-full bg-cyan"></span>
</div>

<style>
	.bar {
		animation: progress 1.1s cubic-bezier(0.4, 0, 0.2, 1) infinite;
	}
	@keyframes progress {
		from {
			transform: translateX(-100%);
		}
		to {
			transform: translateX(300%);
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.bar {
			animation: none;
			width: 100%;
			opacity: 0.6;
		}
	}
</style>
