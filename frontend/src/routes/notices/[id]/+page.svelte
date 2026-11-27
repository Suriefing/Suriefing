<script lang="ts">
	import { page } from '$app/state';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import { toggleNoticeSchedule } from '#lib/schedule-actions.ts';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import type { Notice } from '#lib/types.ts';
	import { daysUntil, ddayLabel, formatDayLong } from '#lib/utils/date.ts';

	let notice = $state<Notice | null>(null);
	let failed = $state(false);

	$effect(() => {
		const id = page.params.id!;
		let stale = false;
		notice = null;
		failed = false;
		api
			.getNotice(id)
			.then((n) => !stale && (notice = n))
			.catch(() => !stale && (failed = true));
		return () => (stale = true);
	});

	// 읽음 처리 (로그인 사용자만, 서버 저장). 바로 들어온 경우 세션 확인이 끝난 뒤 실행된다
	let markedId: string | null = null;
	$effect(() => {
		if (notice && session.authed && !notice.read && markedId !== notice.id) {
			markedId = notice.id;
			api.markRead(notice.id).catch(() => {});
		}
	});

	const added = $derived(notice ? !!schedule.eventForNotice(notice.id) : false);
</script>

<svelte:head>
	<title>{notice?.title ?? t('notice.fallbackTitle')} — Suriefing</title>
</svelte:head>

<div class="mx-auto w-full max-w-2xl md:px-8">
	<PageHeader
		title={notice ? t(`channel.${notice.channel}`) : t('notice.fallbackTitle')}
		back={resolve('/')}
	/>

	<article class="px-4 pb-12 md:px-0">
		{#if failed}
			<p class="py-20 text-center text-[14px] text-fg-3">{t('notice.notFound')}</p>
		{:else if !notice}
			<div class="space-y-3 pt-4">
				<Skeleton class="h-6 w-4/5" />
				<Skeleton class="h-4 w-32" />
				<Skeleton class="mt-6 h-40 w-full rounded-2xl" />
			</div>
		{:else}
			<div class="pt-4 md:pt-0">
				{#if notice.importance === 'high'}
					<span
						class="mb-2 inline-block rounded bg-accent-soft px-1.5 py-px text-[12px] font-semibold text-accent-ink"
						>{t('common.important')}</span
					>
				{/if}
				<h2 class="text-[22px] leading-snug font-bold tracking-tight md:text-[26px]">
					{notice.title}
				</h2>
				<p class="mt-2 text-[13.5px] text-fg-3 tabular">
					{t('notice.posted', { date: formatDayLong(new Date(notice.postedAt)) })}
				</p>
			</div>

			{#if notice.matches?.length}
				<p
					class="mt-5 flex flex-wrap items-center gap-x-2 gap-y-1 rounded-xl border border-line bg-surface px-4 py-3 text-[13.5px]"
				>
					<span class="font-semibold">{t('notice.forYouTitle')}</span>
					<span class="text-fg-3">
						{notice.matches.map((m) => t(`match.${m}`)).join(', ')}
					</span>
				</p>
			{/if}

			<dl
				class="mt-6 grid grid-cols-2 divide-x divide-line rounded-2xl border border-line bg-surface"
			>
				<div class="px-5 py-4">
					<dt class="text-[12.5px] text-fg-3">{t('notice.deadline')}</dt>
					<dd class="mt-1 text-[15px] font-semibold tabular">
						{#if notice.deadline}
							{formatDayLong(notice.deadline)}
							{#if daysUntil(notice.deadline) >= 0}
								<span class="ml-1 text-[13px] font-semibold text-accent-ink"
									>{ddayLabel(notice.deadline)}</span
								>
							{/if}
						{:else}
							<span class="text-fg-3">{t('notice.none')}</span>
						{/if}
					</dd>
				</div>
				<div class="px-5 py-4">
					<dt class="text-[12.5px] text-fg-3">{t('notice.target')}</dt>
					<dd class="mt-1 text-[15px] font-semibold">{notice.targets.join(', ')}</dd>
				</div>
			</dl>

			<section class="mt-6">
				<h3 class="text-[13px] font-semibold text-fg-3">{t('notice.aiSummary')}</h3>
				<p class="mt-2 text-[17px] leading-relaxed font-semibold">{notice.summary}</p>
				<ul class="mt-4 space-y-2.5">
					{#each notice.points as point, i (i)}
						<li class="flex gap-3 text-[15px] leading-relaxed text-fg-2">
							<span class="mt-[0.6em] size-1.5 shrink-0 rounded-full bg-fg-3"></span>
							{point}
						</li>
					{/each}
				</ul>
				<p class="mt-5 text-[12px] text-fg-3">
					{t('notice.aiDisclaimer')}
				</p>
			</section>

			<div
				class="sticky bottom-[calc(4rem+env(safe-area-inset-bottom))] -mx-4 mt-8 flex gap-2 border-t border-line bg-canvas/90 px-4 py-3 backdrop-blur-xl md:static md:mx-0 md:border-0 md:bg-transparent md:p-0 md:backdrop-blur-none"
			>
				<button
					type="button"
					onclick={() => notice && toggleNoticeSchedule(notice)}
					aria-pressed={added}
					class="flex h-12 flex-1 items-center justify-center gap-1.5 rounded-xl text-[15px] font-semibold transition-colors md:flex-none md:px-6
						{added ? 'bg-brand-soft text-fg' : 'bg-brand text-on-brand hover:bg-brand-hover'}"
				>
					<Icon name={added ? 'check' : 'plus'} size={18} stroke={2.2} />
					{added ? t('notice.added') : t('notice.addSchedule')}
				</button>
				<!-- eslint-disable svelte/no-navigation-without-resolve -- 외부 링크 -->
				<a
					href={notice.url}
					target="_blank"
					rel="noopener noreferrer"
					class="flex h-12 flex-1 items-center justify-center gap-1.5 rounded-xl border border-line-strong bg-surface text-[15px] font-semibold text-fg-2 hover:text-fg md:flex-none md:px-6"
				>
					{t('notice.original')}
					<Icon name="external" size={16} />
				</a>
				<!-- eslint-enable svelte/no-navigation-without-resolve -->
			</div>
		{/if}
	</article>
</div>
