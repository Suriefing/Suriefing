<script lang="ts">
	import 'pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css';
	import './layout.css';
	import { onMount } from 'svelte';
	import type { LayoutProps } from './$types';
	import Sidebar from '#lib/components/Sidebar.svelte';
	import BottomNav from '#lib/components/BottomNav.svelte';
	import Toaster from '#lib/components/Toaster.svelte';
	import GuideDialog from '#lib/components/GuideDialog.svelte';
	import { guide } from '#lib/stores/guide.svelte.ts';
	import { app } from '#lib/stores/app.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { i18n } from '#lib/i18n/index.svelte.ts';

	let { children }: LayoutProps = $props();

	onMount(() => {
		i18n.init();
		app.init();
		session.load().then(() => {
			i18n.adoptProfile(session.user?.profile?.language);
			schedule.load();
			guide.autoShow();
		});
	});
</script>

<!--
	반응형 3단계
	- 모바일 (< 768px): 상단 페이지 헤더 + 하단 탭 바
	- 태블릿 (768–1279px): 좌측 아이콘 레일
	- PC (≥ 1280px): 좌측 사이드바 + 페이지별 2단 레이아웃
-->
<div class="flex min-h-dvh">
	<Sidebar />
	<div class="min-w-0 flex-1 pb-[calc(4rem+env(safe-area-inset-bottom))] md:pb-0">
		{@render children()}
	</div>
</div>
<BottomNav />
<Toaster />
<GuideDialog />
