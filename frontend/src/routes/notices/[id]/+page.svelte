<script lang="ts">
	import Seo from '#lib/components/Seo.svelte';
	import { page } from '$app/state';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/index.ts';
	import { channelName, i18n, t } from '#lib/i18n/index.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import SessionLabel from '#lib/components/SessionLabel.svelte';
	import { rise } from '#lib/motion.ts';
	import { changeActivitySessions, toggleActivitySchedule } from '#lib/schedule-actions.ts';
	import { bookmarks } from '#lib/stores/bookmarks.svelte.ts';
	import { schedule } from '#lib/stores/schedule.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import type { ActivitySession, Notice, NoticeActivity } from '#lib/types.ts';
	import { homeState } from '#lib/stores/home.svelte.ts';
	import { mapState } from '#lib/stores/map.svelte.ts';
	import {
		daysUntil,
		ddayLabel,
		formatDateYmd,
		formatDayLong,
		formatDayShort
	} from '#lib/utils/date.ts';

	let notice = $state<Notice | null>(null);
	let failed = $state(false);

	/** 다시 받기 (세부 일정이 바뀌어 담기가 실패했을 때) */
	let reloadKey = $state(0);
	$effect(() => {
		const id = page.params.id!;
		const silent = reloadKey > 0;
		let stale = false;
		if (!silent) notice = null;
		failed = false;
		api
			.getNotice(id)
			.then((n) => !stale && (notice = n))
			.catch(() => !stale && !silent && (failed = true));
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

	async function toggleActivity(a: NoticeActivity, sessionIds?: string[]) {
		if (!(await toggleActivitySchedule(a, sessionIds))) reloadKey++;
	}

	/** 세부 일정이 둘 이상이면 전체 / 골라서 담는다 (세부 일정 id 가 있어야 — 백엔드 배포 전에는 없다) */
	const canPick = (a: NoticeActivity) => a.sessions.length >= 2 && a.sessions.every((x) => x.id);

	/** 담은 세부 일정 (체크 표시) */
	const savedIds = (a: NoticeActivity) => schedule.savedSessionIds(a);

	/** 활동 줄 버튼: 세부 일정을 고를 수 있는 활동을 이미 담았으면 빼지 않고 담은 줄을 바꾸는 선택창을 연다 */
	function onRowButton(a: NoticeActivity) {
		if (session.authed && canPick(a) && schedule.isActivitySaved(a)) startPicking(a);
		else toggleActivity(a);
	}

	/** 세부 일정을 고르는 중인 활동과 고른 세부 일정 id */
	let picking = $state<string | null>(null);
	let picked = $state<string[]>([]);

	function startPicking(a: NoticeActivity) {
		picking = a.id;
		// 담았으면 담은 줄을, 아니면 팔로우한 건물이 들어 있는 줄을 미리 골라 둔다 (캠퍼스맵에서 건물 목록을 받아 둔 경우)
		if (schedule.isActivitySaved(a)) {
			picked = [...savedIds(a)];
			return;
		}
		const followed = new Set(
			(mapState.buildings ?? [])
				.filter((b) => b.followed && b.apiId !== undefined)
				.map((b) => b.apiId)
		);
		picked = a.sessions
			.filter((x) => x.buildings.some((b) => followed.has(b.id)))
			.map((x) => x.id!);
	}

	function togglePicked(id: string) {
		picked = picked.includes(id) ? picked.filter((x) => x !== id) : [...picked, id];
	}

	/** 선택창 확정: 새로 담기 / 담은 줄 바꾸기 / (담은 상태에서 모두 해제하면) 일정에서 빼기 */
	async function confirmPicked(a: NoticeActivity) {
		const ids = a.sessions.map((x) => x.id!).filter((id) => picked.includes(id));
		const saved = schedule.isActivitySaved(a);
		if (!ids.length && !saved) return;
		picking = null;
		if (!saved) await toggleActivity(a, ids);
		else if (!ids.length) await toggleActivity(a);
		else if (!(await changeActivitySessions(a, ids))) reloadKey++;
	}

	/** 담은 활동을 '전체 담기' — 고른 줄을 전체로 바꾼다 */
	async function addAll(a: NoticeActivity) {
		if (!schedule.isActivitySaved(a)) return toggleActivity(a);
		if (
			!(await changeActivitySessions(
				a,
				a.sessions.map((x) => x.id!)
			))
		)
			reloadKey++;
	}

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

{#snippet sessionLine(x: ActivitySession)}
	<!-- 세부 일정 한 줄: [구분 이름] 날짜·시각 건물·장소 -->
	<SessionLabel label={x.label} />
	<span class="shrink-0">{periodAt(x.startDate, x.endDate, x.startTime, x.endTime)}</span>
	<span class="min-w-0 truncate text-fg-3">{sessionPlace(x)}</span>
{/snippet}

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
									{#if a.sessions.length && picking === a.id}
										<!-- 골라서 담기: 줄마다 체크 -->
										<fieldset class="mt-2 rounded-xl bg-canvas px-1.5 py-1">
											<legend class="sr-only">{t('notice.pickSessions')}</legend>
											{#each a.sessions as x, i (x.id ?? i)}
												<label
													class="flex cursor-pointer items-center gap-2 rounded-lg px-1.5 py-1.5 text-[12.5px] text-fg-2 tabular hover:bg-subtle"
												>
													<input
														type="checkbox"
														checked={picked.includes(x.id!)}
														onchange={() => togglePicked(x.id!)}
														class="size-4 shrink-0 accent-[var(--brand)]"
													/>
													{@render sessionLine(x)}
												</label>
											{/each}
										</fieldset>
										<div class="mt-2 flex gap-2">
											<button
												type="button"
												onclick={() => (picking = null)}
												class="h-9 rounded-full px-3.5 text-[13px] font-medium text-fg-2 hover:bg-subtle"
											>
												{t('common.cancel')}
											</button>
											<button
												type="button"
												disabled={!picked.length && !saved}
												onclick={() => confirmPicked(a)}
												class="h-9 rounded-full bg-brand px-4 text-[13px] font-semibold text-on-brand transition-colors hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-40"
											>
												<!-- 담은 상태: 고른 줄로 바꾸기 (모두 해제하면 일정에서 빼기) -->
												{!saved
													? t('notice.addNSelected', { n: picked.length })
													: picked.length
														? t('notice.changeNSelected', { n: picked.length })
														: t('notice.removeAllSessions')}
											</button>
										</div>
									{:else if a.sessions.length}
										{@const savedSessions = canPick(a) ? savedIds(a) : []}
										<ul class="mt-2 space-y-1 rounded-xl bg-canvas px-3 py-2">
											{#each a.sessions as x, i (x.id ?? i)}
												<li class="flex items-center gap-2 text-[12.5px] text-fg-2 tabular">
													<!-- 담은 세부 일정에 체크 -->
													{#if savedSessions.length}
														<span class="flex size-4 shrink-0 items-center justify-center">
															{#if x.id && savedSessions.includes(x.id)}
																<Icon name="check" size={14} stroke={2.4} class="text-accent-ink" />
																<span class="sr-only">{t('notice.chipAdded')}</span>
															{/if}
														</span>
													{/if}
													{@render sessionLine(x)}
												</li>
											{/each}
										</ul>
										<!-- 세부 일정이 둘 이상이면 전체 / 골라서 담기 -->
										{#if dated && canPick(a)}
											<div class="mt-2 flex gap-2">
												<!-- 이미 전체를 담았으면 '전체 담기'는 숨긴다 -->
												{#if savedSessions.length < a.sessions.length}
													<button
														type="button"
														onclick={() => addAll(a)}
														class="flex h-8 items-center gap-1 rounded-full border border-line-strong px-3 text-[12.5px] font-medium text-fg-2 transition-colors hover:border-fg-3 hover:text-fg"
													>
														<Icon name="plus" size={14} stroke={2.2} />
														{t('notice.addAll')}
													</button>
												{/if}
												<button
													type="button"
													onclick={() => (session.authed ? startPicking(a) : toggleActivity(a))}
													class="flex h-8 items-center gap-1 rounded-full border border-line-strong px-3 text-[12.5px] font-medium text-fg-2 transition-colors hover:border-fg-3 hover:text-fg"
												>
													<Icon name="check" size={14} stroke={2.2} />
													{t('notice.addSelected')}
												</button>
											</div>
										{/if}
									{/if}
								</div>
								<!-- 날짜 있는 활동은 항상 '+ 일정' / '추가됨'. 고를 수 있는 활동의 '추가됨'은 빼지 않고 담은 줄을 바꾸는 선택창을 연다 -->
								{#if dated}
									<button
										type="button"
										onclick={() => onRowButton(a)}
										aria-pressed={saved}
										aria-label="{a.title} {saved
											? canPick(a)
												? t('notice.pickSessions')
												: t('notice.removeSchedule')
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
