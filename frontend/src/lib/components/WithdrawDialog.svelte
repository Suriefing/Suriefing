<script lang="ts">
	import { t } from '#lib/i18n/index.svelte.ts';
	import Modal from './Modal.svelte';

	interface Props {
		open: boolean;
		busy?: boolean;
		onconfirm: () => void;
		onclose: () => void;
	}

	let { open, busy = false, onconfirm, onclose }: Props = $props();

	const ITEMS = [
		'my.withdrawItem1',
		'my.withdrawItem2',
		'my.withdrawItem3',
		'my.withdrawItem4'
	] as const;
</script>

<Modal {open} {onclose} labelledby="withdraw-title" dismissible={!busy}>
	<h2 id="withdraw-title" class="text-[20px] font-bold tracking-tight">
		{t('my.withdrawTitle')}
	</h2>
	<p class="mt-2 text-[14.5px] leading-relaxed text-fg-2">{t('my.withdrawBody')}</p>
	<ul class="mt-4 space-y-2 rounded-2xl bg-subtle px-4 py-3.5">
		{#each ITEMS as key (key)}
			<li class="flex gap-3 text-[14px] leading-relaxed text-fg-2">
				<span class="mt-[0.6em] size-1.5 shrink-0 rounded-full bg-fg-3"></span>
				{t(key)}
			</li>
		{/each}
	</ul>
	<p class="mt-3 text-[12.5px] leading-relaxed text-fg-3">{t('my.withdrawKakao')}</p>

	<div class="mt-6 flex gap-2">
		<button
			type="button"
			onclick={onclose}
			disabled={busy}
			class="h-12 flex-1 rounded-xl border border-line-strong bg-surface text-[14.5px] font-semibold text-fg-2 hover:text-fg disabled:opacity-60"
		>
			{t('my.withdrawCancel')}
		</button>
		<button
			type="button"
			onclick={onconfirm}
			disabled={busy}
			class="h-12 flex-1 rounded-xl bg-danger text-[14.5px] font-semibold text-white hover:bg-danger-hover disabled:opacity-60"
		>
			{busy ? t('my.withdrawing') : t('my.withdrawConfirm')}
		</button>
	</div>
</Modal>
