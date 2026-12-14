<script lang="ts">
	/*
	 * 일정 삭제 확인 (일정 탭)
	 * - 연관된 일정(같은 일정의 신청·활동 줄, 같은 공지에서 담은 일정)이 있으면
	 *   '이 일정만 지우기' / '연관된 일정 모두 지우기' 중에서 고른다
	 * - 없으면 지울지만 묻는다
	 */
	import { t } from '#lib/i18n/index.svelte.ts';
	import type { ScheduleEvent } from '#lib/types.ts';
	import Modal from './Modal.svelte';

	interface Props {
		event: ScheduleEvent | null;
		related: ScheduleEvent[];
		busy?: boolean;
		ononly: () => void;
		onall: () => void;
		onclose: () => void;
	}

	let { event, related, busy = false, ononly, onall, onclose }: Props = $props();

	// 닫히는 동안에도 내용이 사라지지 않게 마지막 일정을 기억한다
	let shown = $state<ScheduleEvent | null>(null);
	$effect(() => {
		if (event) shown = event;
	});
</script>

<Modal
	open={!!event}
	{onclose}
	labelledby="delete-event-title"
	dismissible={!busy}
	width="md:max-w-sm"
>
	<h2 id="delete-event-title" class="text-[19px] font-bold tracking-tight">
		{related.length ? t('schedule.deleteOnlyTitle') : t('schedule.deleteTitle')}
	</h2>
	<p class="mt-2 text-[15px] leading-snug font-semibold">{shown?.title}</p>
	{#if related.length}
		<p class="mt-3 text-[14px] leading-relaxed text-fg-2">
			{t('schedule.deleteRelatedBody', { n: related.length })}
		</p>
	{/if}
	{#if related.length}
		<ul class="mt-3 space-y-1 rounded-2xl bg-subtle px-4 py-3">
			{#each related as r (r.id + (r.phase ?? ''))}
				<li class="truncate text-[13.5px] text-fg-2">{r.title}</li>
			{/each}
		</ul>
	{/if}

	<div class="mt-6 grid gap-2">
		<button
			type="button"
			onclick={ononly}
			disabled={busy}
			class="h-12 rounded-xl bg-danger text-[14.5px] font-semibold text-white hover:bg-danger-hover disabled:opacity-60"
		>
			{related.length ? t('schedule.deleteOnly') : t('schedule.deleteConfirm')}
		</button>
		{#if related.length}
			<button
				type="button"
				onclick={onall}
				disabled={busy}
				class="h-12 rounded-xl border border-line-strong text-[14.5px] font-semibold text-danger hover:bg-danger/5 disabled:opacity-60"
			>
				{t('schedule.deleteAll', { n: related.length + 1 })}
			</button>
		{/if}
		<button
			type="button"
			onclick={onclose}
			disabled={busy}
			class="h-11 rounded-xl text-[14px] font-medium text-fg-3 hover:text-fg-2"
		>
			{t('common.cancel')}
		</button>
	</div>
</Modal>
