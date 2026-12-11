<script lang="ts">
	/*
	 * 페이지 제목 + 검색·공유용 메타 태그.
	 * 메타 태그는 app.html 에 하나씩만 두고 여기서 내용을 바꾼다 (같은 태그가 여러 개 생기지 않게).
	 * 링크 미리보기 봇용 정적 HTML 은 빌드 후 scripts/seo-pages.js 가 만든다.
	 */
	import { page } from '$app/state';
	import { descriptionOf } from '#lib/seo-pages.js';

	interface Props {
		/** 문서 제목 전체 (예: '학식 | Suriefing') */
		title: string;
		/** 없으면 seo-pages.js 의 이 경로 설명 */
		description?: string | null;
	}

	let { title, description }: Props = $props();

	const desc = $derived(description || descriptionOf(page.url.pathname));

	$effect(() => {
		const set = (selector: string, value: string) =>
			document.head.querySelector(selector)?.setAttribute('content', value);
		set('meta[name="description"]', desc);
		set('meta[property="og:title"]', title);
		set('meta[property="og:description"]', desc);
		set('meta[property="og:url"]', page.url.origin + page.url.pathname);
		set('meta[name="twitter:title"]', title);
		set('meta[name="twitter:description"]', desc);
	});
</script>

<svelte:head>
	<title>{title}</title>
</svelte:head>
