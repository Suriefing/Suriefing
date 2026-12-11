<script lang="ts">
	// 저장하지 않은 변경 사항이 있는데 다른 페이지로 가려 할 때 (마이 > 내 정보)
	import { t } from '#lib/i18n/index.svelte.ts';
	import Modal from './Modal.svelte';

	interface Props {
		open: boolean;
		saving?: boolean;
		onsave: () => void;
		ondiscard: () => void;
		onclose: () => void;
	}

	let { open, saving = false, onsave, ondiscard, onclose }: Props = $props();
</script>

<Modal {open} {onclose} labelledby="unsaved-title" dismissible={!saving} width="md:max-w-sm">
	<h2 id="unsaved-title" class="text-[19px] font-bold tracking-tight">{t('unsaved.title')}</h2>
	<p class="mt-2 text-[14.5px] leading-relaxed text-fg-2">{t('unsaved.body')}</p>
	<div class="mt-6 grid gap-2">
		<button
			type="button"
			onclick={onsave}
			disabled={saving}
			class="h-12 rounded-xl bg-brand text-[14.5px] font-semibold text-on-brand hover:bg-brand-hover disabled:opacity-60"
		>
			{saving ? t('my.saving') : t('unsaved.save')}
		</button>
		<button
			type="button"
			onclick={ondiscard}
			disabled={saving}
			class="h-12 rounded-xl border border-line-strong text-[14.5px] font-semibold text-fg-2 hover:text-fg disabled:opacity-60"
		>
			{t('unsaved.discard')}
		</button>
		<button
			type="button"
			onclick={onclose}
			disabled={saving}
			class="h-11 rounded-xl text-[14px] font-medium text-fg-3 hover:text-fg-2"
		>
			{t('unsaved.stay')}
		</button>
	</div>
</Modal>
