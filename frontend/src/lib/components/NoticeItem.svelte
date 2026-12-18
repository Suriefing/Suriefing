<script lang="ts">
	import { resolve } from '$app/paths';
	import { channelName, t } from '#lib/i18n/index.svelte.ts';
	import { bookmarks } from '#lib/stores/bookmarks.svelte.ts';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { toggleNoticeSchedule } from '#lib/schedule-actions.ts';
	import type { Notice } from '#lib/types.ts';
	import { daysUntil, ddayLabel, formatRelative } from '#lib/utils/date.ts';
	import Icon from './Icon.svelte';
	import { rise, stagger } from '#lib/motion.ts';

	/** index: 목록에서의 순서 — 앞쪽 항목부터 차례로 나타나게 한다 */
	let { notice, index = 0 }: { notice: Notice; index?: number } = $props();

	const added = $derived(schedule.isSaved(notice));
	const starred = $derived(bookmarks.isBookmarked(notice));
	const left = $derived(notice.deadline ? daysUntil(notice.deadline) : null);
	const urgent = $derived(left !== null && left >= 0 && left <= 3);
	/** 긴급·필수 공지에만 '중요' 배지 */
	const badge = $derived(
		notice.importance === 'urgent' || notice.importance === 'required' ? notice.importance : null
	);
</script>

<article
	in:rise={{ delay: stagger(index) }}
	class="group relative flex gap-4 px-5 py-4.5 transition-colors hover:bg-subtle/60"
>
	{#if notice.read === false}
		<!-- 읽지 않은 공지 표시 (로그인 사용자만 read 가 true/false) -->
		<span
			class="absolute top-[1.45rem] left-2 size-1.5 rounded-full bg-cyan"
			title={t('notice.unreadLabel')}
			aria-hidden="true"
		></span>
	{/if}
	<div class="min-w-0 flex-1">
		<div class="flex items-center gap-2 text-[12.5px]">
			<span class="font-medium {notice.read ? 'text-fg-3' : 'text-fg-2'}"
				>{channelName(notice.channel)}</span
			>
			{#if notice.matchesMe}
				<!-- 맞춤 공지: 내 설정과 맞는 공지 (서버가 matches_me 로 알려줌) -->
				<span
					class="rounded border border-line-strong px-1.5 text-[11.5px] leading-[1.35rem] font-semibold text-fg"
					title={t('notice.forYouTitle')}>{t('notice.forYou')}</span
				>
			{/if}
			{#if badge}
				<span
					class="rounded bg-accent-soft px-1.5 py-px text-[11.5px] font-semibold text-accent-ink"
					>{t(`importance.${badge}`)}</span
				>
			{/if}
		</div>

		<!-- 읽은 공지: 제목·요약을 한 단계 흐리게 -->
		<h3
			class="mt-1 text-[15.5px] leading-snug {notice.read
				? 'font-medium text-fg-2'
				: 'font-semibold text-fg'}"
		>
			<a
				href={resolve('/notices/[id]', { id: notice.id })}
				class="after:absolute after:inset-0 after:content-['']"
			>
				{notice.title}
				{#if notice.read}<span class="sr-only">({t('notice.readLabel')})</span>
				{:else if notice.read === false}<span class="sr-only">({t('notice.unreadLabel')})</span
					>{/if}
			</a>
		</h3>
		{#if notice.summary}
			<p
				class="mt-1 line-clamp-2 text-[14px] leading-relaxed {notice.read
					? 'text-fg-3'
					: 'text-fg-2'}"
			>
				{notice.summary}
			</p>
		{/if}

		<div class="mt-2 flex items-center gap-2 text-[12.5px] text-fg-3 tabular">
			<span>{formatRelative(notice.postedAt)}</span>
			{#if notice.deadline && left !== null && left >= 0}
				<span aria-hidden="true">·</span>
				<span class={urgent ? 'font-semibold text-fg' : ''}
					>{t('notice.deadlineDday', { dday: ddayLabel(notice.deadline) })}</span
				>
			{/if}
		</div>
	</div>

	<div class="relative z-10 flex shrink-0 items-start gap-1 pt-5">
		<!-- 별표 저장 (채우면 저장됨) -->
		<button
			type="button"
			onclick={() => bookmarks.toggle(notice)}
			aria-pressed={starred}
			aria-label={starred ? t('bookmark.remove') : t('bookmark.add')}
			class="flex size-8 items-center justify-center rounded-full transition-colors hover:bg-subtle
				{starred ? 'text-accent' : 'text-fg-3 hover:text-fg-2'}"
		>
			<Icon name="star" size={18} class={starred ? 'fill-current' : ''} />
		</button>
		<!-- 담을 활동(schedule_activity_id: 대표 활동, 또는 날짜 있는 활동이 하나뿐일 때)이 있을 때만. 이미 담았으면 뺄 수 있게 -->
		{#if notice.scheduleActivityId || added}
			<button
				type="button"
				onclick={() => toggleNoticeSchedule(notice)}
				aria-pressed={added}
				aria-label={added ? t('notice.removeSchedule') : t('notice.addSchedule')}
				class="flex h-8 items-center gap-1 rounded-full border px-3 text-[12.5px] font-medium transition-colors
				{added
					? 'border-transparent bg-brand-soft text-fg'
					: 'border-line-strong text-fg-2 hover:border-fg-3 hover:text-fg'}"
			>
				<Icon name={added ? 'check' : 'plus'} size={14} stroke={2.2} />
				<span class="hidden sm:inline">{added ? t('notice.chipAdded') : t('notice.chipAdd')}</span>
			</button>
		{/if}
	</div>
</article>
