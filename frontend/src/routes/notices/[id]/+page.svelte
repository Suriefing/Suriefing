<script lang="ts">
	import Seo from '#lib/components/Seo.svelte';
	import { page } from '$app/state';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { channelName, i18n, t } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import { rise } from '#lib/motion.ts';
	import { toggleActivitySchedule, toggleNoticeSchedule } from '#lib/schedule-actions.ts';
	import { bookmarks } from '#lib/stores/bookmarks.svelte.ts';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import type { ActivitySession, Notice } from '#lib/types.ts';
	import { homeState } from '#lib/stores/home.svelte.ts';
	import {
		daysUntil,
		ddayLabel,
		formatDateYmd,
		formatDayLong,
		formatDayShort
	} from '#lib/utils/date.ts';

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
			homeState.markRead(notice.id);
		}
	});

	const added = $derived(notice ? schedule.isSaved(notice) : false);
	const badge = $derived(
		notice?.importance === 'urgent' || notice?.importance === 'required' ? notice.importance : null
	);

	/** 대상 문구 — 아무 제한이 없으면 '전체' */
	const targetText = $derived.by(() => {
		const g = notice?.target;
		if (!g) return t('notice.targetAll');
		const parts: string[] = g.affiliations.map((a) => i18n.tr(`my.affiliation.${a}`, a));
		if (g.grades.length)
			parts.push(
				g.grades
					.map((x) => (x >= 5 ? t('my.extraSemester') : t('notice.targetGrade', { g: x })))
					.join('·')
			);
		// 학적 (재학·휴학·졸업)
		if (g.statuses.length)
			parts.push(g.statuses.map((x) => i18n.tr(`my.status.${x}`, x)).join('·'));
		parts.push(...g.majors);
		if (g.dormOnly) parts.push(t('notice.targetDorm'));
		if (g.internationalOnly) parts.push(t('notice.targetInternational'));
		if (g.shuttleOnly) parts.push(t('notice.targetShuttle'));
		return parts.length ? parts.join(', ') : t('notice.targetAll');
	});

	/** 활동이 있는 공지는 공지 단위가 아니라 활동마다 일정에 담는다 */
	const activities = $derived(notice?.activities ?? []);

	/** 12.1 – 12.5 / ~ 12.5 / 12.1 */
	function period(start?: string, end?: string) {
		if (start && end && start !== end) return `${formatDayShort(start)} – ${formatDayShort(end)}`;
		if (!start && end) return `~ ${formatDayShort(end)}`;
		return formatDayShort((start ?? end)!);
	}

	/** 기간 + 시각: '12.1 09:00 – 12.5 18:00', 하루면 '12.1 09:00–18:00' */
	function periodAt(start?: string, end?: string, startTime?: string, endTime?: string) {
		if (start && end && start !== end)
			return `${[formatDayShort(start), startTime].filter(Boolean).join(' ')} – ${[formatDayShort(end), endTime].filter(Boolean).join(' ')}`;
		const day = period(start, end);
		if (!startTime && !endTime) return day;
		return `${day} ${startTime ?? ''}${endTime ? `–${endTime}` : ''}`.trim();
	}

	/** 세부 일정의 장소: 본교 전체 / 연결된 건물 / 공지에 적힌 장소 */
	function sessionPlace(x: ActivitySession) {
		if (x.campusWide) return t('notice.campusWide');
		if (x.buildings.length) return x.buildings.map((b) => b.name).join(', ');
		return x.location ?? '';
	}

	/** 활동이 많으면(최대 15개) 처음엔 몇 개만 */
	const ACTIVITY_PREVIEW = 5;
	let showAllActivities = $state(false);

	let expanded = $state(false);
	const longContent = $derived((notice?.content?.length ?? 0) > 420);
</script>

<!-- 공지 상세 제목: '공지 | {공지 제목}' (불러오기 전에는 '공지 | Suriefing') -->
<Seo
	title="{t('notice.fallbackTitle')} | {notice?.title ?? 'Suriefing'}"
	description={notice?.summary}
/>

<div class="mx-auto w-full max-w-2xl md:px-8">
	<PageHeader
		title={notice ? channelName(notice.channel) : t('notice.fallbackTitle')}
		back={resolve('/')}
	>
		{#snippet actions()}
			{#if notice}
				{@const starred = bookmarks.isBookmarked(notice)}
				<!-- 별표 저장 -->
				<button
					type="button"
					onclick={() => notice && bookmarks.toggle(notice)}
					aria-pressed={starred}
					aria-label={starred ? t('bookmark.remove') : t('bookmark.add')}
					class="flex size-10 items-center justify-center rounded-full transition-colors hover:bg-subtle
						{starred ? 'text-accent' : 'text-fg-2 hover:text-fg'}"
				>
					<Icon name="star" size={21} class={starred ? 'fill-current' : ''} />
				</button>
			{/if}
		{/snippet}
	</PageHeader>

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
			<div in:rise class="pt-4 md:pt-0">
				<!-- 중요도(긴급·중요) 배지 옆에 맞춤 배지 — 목록과 같은 모양 -->
				{#if badge || notice.matchesMe}
					<div class="mb-2 flex items-center gap-1.5">
						{#if badge}
							<span
								class="rounded bg-accent-soft px-1.5 py-px text-[12px] font-semibold text-accent-ink"
								>{t(`importance.${badge}`)}</span
							>
						{/if}
						{#if notice.matchesMe}
							<span
								class="rounded border border-line-strong px-1.5 text-[12px] leading-[1.35rem] font-semibold text-fg"
								title={t('notice.forYouTitle')}>{t('notice.forYou')}</span
							>
						{/if}
					</div>
				{/if}
				<h2 class="text-[22px] leading-snug font-bold tracking-tight md:text-[26px]">
					{notice.title}
				</h2>
				<p class="mt-2 text-[13.5px] text-fg-3 tabular">
					{formatDateYmd(new Date(notice.postedAt))}
				</p>
			</div>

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
					<dd class="mt-1 text-[15px] font-semibold">{targetText}</dd>
				</div>
			</dl>

			<!-- 활동별 일정: 공지 하나의 신청·발표·행사·납부 등이 각각 활동이고, 활동마다 담는다 -->
			{#if activities.length}
				<section class="mt-6">
					<h3 class="text-[13px] font-semibold text-fg-3">{t('notice.activities')}</h3>
					<ul class="mt-2 divide-y divide-line rounded-2xl border border-line bg-surface">
						{#each showAllActivities ? activities : activities.slice(0, ACTIVITY_PREVIEW) as a (a.id)}
							{@const saved = schedule.isActivitySaved(a)}
							{@const dated = !!(a.startDate || a.endDate)}
							<li class="flex items-start gap-3 px-5 py-4">
								<div class="min-w-0 flex-1">
									<p class="text-[15px] leading-snug font-semibold">{a.title}</p>
									<dl class="mt-1.5 space-y-0.5 text-[13px] text-fg-2 tabular">
										{#if a.startDate}
											<div class="flex gap-2">
												<dt class="w-10 shrink-0 text-fg-3">{t('notice.activityWhen')}</dt>
												<dd>{periodAt(a.startDate, a.endDate, a.startTime, a.endTime)}</dd>
											</div>
										{:else if a.endDate}
											<!-- 마감일만 있는 일정 (예: 정규 퇴사 12.22 17:00 까지) -->
											<div class="flex gap-2">
												<dt class="w-10 shrink-0 text-fg-3">{t('notice.activityDue')}</dt>
												<dd>{[formatDayShort(a.endDate), a.endTime].filter(Boolean).join(' ')}</dd>
											</div>
										{/if}
										{#if a.location}
											<div class="flex gap-2">
												<dt class="w-10 shrink-0 text-fg-3">{t('notice.activityWhere')}</dt>
												<dd class="min-w-0">{a.location}</dd>
											</div>
										{/if}
									</dl>
									<!-- 세부 일정: 같은 활동이 날짜·시간·건물을 달리해 여러 번 (일차별 정전, 건물별 단수 등) -->
									{#if a.sessions.length}
										<ul class="mt-2 space-y-1 rounded-xl bg-canvas px-3 py-2">
											{#each a.sessions as x, i (i)}
												<li class="flex gap-2 text-[12.5px] text-fg-2 tabular">
													<span class="shrink-0"
														>{periodAt(x.startDate, x.endDate, x.startTime, x.endTime)}</span
													>
													<span class="min-w-0 truncate text-fg-3">{sessionPlace(x)}</span>
												</li>
											{/each}
										</ul>
									{/if}
								</div>
								{#if dated}
									<button
										type="button"
										onclick={() => toggleActivitySchedule(a)}
										aria-pressed={saved}
										aria-label="{a.title} {saved
											? t('notice.removeSchedule')
											: t('notice.addSchedule')}"
										class="flex h-8 shrink-0 items-center gap-1 rounded-full border px-3 text-[12.5px] font-medium transition-colors
											{saved
											? 'border-transparent bg-brand-soft text-fg'
											: 'border-line-strong text-fg-2 hover:border-fg-3 hover:text-fg'}"
									>
										<Icon name={saved ? 'check' : 'plus'} size={14} stroke={2.2} />
										{saved ? t('notice.chipAdded') : t('notice.chipAdd')}
									</button>
								{/if}
							</li>
						{/each}
					</ul>
					{#if activities.length > ACTIVITY_PREVIEW}
						<button
							type="button"
							onclick={() => (showAllActivities = !showAllActivities)}
							class="mt-2 flex h-10 w-full items-center justify-center gap-1 rounded-xl text-[13.5px] font-medium text-fg-2 hover:bg-subtle"
						>
							{showAllActivities
								? t('notice.collapse')
								: t('notice.moreActivities', { n: activities.length - ACTIVITY_PREVIEW })}
							<Icon
								name="chevron-down"
								size={16}
								class="transition-transform {showAllActivities ? 'rotate-180' : ''}"
							/>
						</button>
					{/if}
				</section>
			{/if}

			<section class="mt-6">
				<h3 class="text-[13px] font-semibold text-fg-3">{t('notice.aiSummary')}</h3>
				{#if notice.summary}
					<p class="mt-2 text-[17px] leading-relaxed font-semibold">{notice.summary}</p>
				{:else}
					<p class="mt-2 text-[14.5px] text-fg-3">{t('notice.noSummary')}</p>
				{/if}
				<p class="mt-3 text-[12px] text-fg-3">{t('notice.aiDisclaimer')}</p>
			</section>

			{#if notice.content}
				<section class="mt-7">
					<h3 class="text-[13px] font-semibold text-fg-3">{t('notice.content')}</h3>
					<p
						class="mt-2 text-[14.5px] leading-relaxed whitespace-pre-line text-fg-2 {longContent &&
						!expanded
							? 'line-clamp-[10]'
							: ''}"
					>
						{notice.content}
					</p>
					{#if longContent}
						<button
							type="button"
							onclick={() => (expanded = !expanded)}
							class="mt-2 text-[13.5px] font-semibold text-fg-2 hover:text-fg"
						>
							{expanded ? t('notice.collapse') : t('notice.expand')}
						</button>
					{/if}
				</section>
			{/if}
			{#if notice.hasAttachment}
				<p class="mt-4 text-[13px] text-fg-3">{t('notice.attachment')}</p>
			{/if}

			<div
				class="sticky bottom-[calc(4rem+env(safe-area-inset-bottom))] -mx-4 mt-8 flex gap-2 border-t border-line bg-canvas/90 px-4 py-3 backdrop-blur-xl md:static md:mx-0 md:border-0 md:bg-transparent md:p-0 md:backdrop-blur-none"
			>
				<!-- 활동이 있으면 활동마다 담고, 날짜(마감일)가 없는 공지는 담을 수 없으니 숨긴다 (이미 담았으면 뺄 수 있게) -->
				{#if !activities.length && (notice.deadline || added)}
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
				{/if}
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
