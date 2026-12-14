<script lang="ts">
	/*
	 * 간단한 확인 창 — '정말 ~할까요?' [취소] [확인]
	 * 되돌릴 수 없는 동작(탈퇴 등)은 tone="danger" 로 빨간 버튼. 로그아웃처럼 되돌릴 수 있는 건 기본(남색)
	 */
	import { t } from '#lib/i18n/index.svelte.ts';
	import Modal from './Modal.svelte';

	interface Props {
		open: boolean;
		title: string;
		/** 설명 문단 (여러 개면 줄을 나눠 보여준다) */
		body?: string[];
		confirmLabel: string;
		tone?: 'default' | 'danger';
		busy?: boolean;
		onconfirm: () => void;
		onclose: () => void;
	}

	let {
		open,
		title,
		body = [],
		confirmLabel,
		tone = 'default',
		busy = false,
		onconfirm,
		onclose
	}: Props = $props();
</script>

<Modal {open} {onclose} labelledby="confirm-title" dismissible={!busy} width="md:max-w-sm">
	<h2 id="confirm-title" class="text-[19px] font-bold tracking-tight">{title}</h2>
	{#each body as line, i (i)}
		<p class="mt-2 text-[14.5px] leading-relaxed text-fg-2">{line}</p>
	{/each}
	<div class="mt-6 flex gap-2">
		<button
			type="button"
			onclick={onclose}
			disabled={busy}
			class="h-12 flex-1 rounded-xl border border-line-strong bg-surface text-[14.5px] font-semibold text-fg-2 hover:text-fg disabled:opacity-60"
		>
			{t('common.cancel')}
		</button>
		<button
			type="button"
			onclick={onconfirm}
			disabled={busy}
			class="h-12 flex-1 rounded-xl text-[14.5px] font-semibold disabled:opacity-60 {tone ===
			'danger'
				? 'bg-danger text-white hover:bg-danger-hover'
				: 'bg-brand text-on-brand hover:bg-brand-hover'}"
		>
			{confirmLabel}
		</button>
	</div>
</Modal>
