<script lang="ts">
	import { t } from '#lib/i18n/index.svelte.ts';

	interface Props {
		open: boolean;
		busy?: boolean;
		onconfirm: () => void;
		onclose: () => void;
	}

	let { open, busy = false, onconfirm, onclose }: Props = $props();

	let dialog: HTMLDialogElement;

	$effect(() => {
		if (open && !dialog.open) {
			dialog.showModal();
			dialog.focus();
		} else if (!open && dialog.open) {
			dialog.close();
		}
	});

	const ITEMS = [
		'my.withdrawItem1',
		'my.withdrawItem2',
		'my.withdrawItem3',
		'my.withdrawItem4'
	] as const;
</script>

<!-- 모바일: 하단 시트 / 태블릿·PC: 가운데 대화상자 -->
<dialog
	bind:this={dialog}
	onclose={() => open && onclose()}
	oncancel={(e) => busy && e.preventDefault()}
	aria-labelledby="withdraw-title"
	tabindex="-1"
	class="withdraw m-0 mt-auto w-full max-w-none rounded-t-3xl bg-surface p-0 text-fg outline-none md:m-auto md:max-w-md md:rounded-3xl"
>
	<div class="px-6 pt-6 pb-[calc(1.25rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-7">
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
				class="h-12 flex-1 rounded-xl bg-brand text-[14.5px] font-semibold text-on-brand hover:bg-brand-hover disabled:opacity-60"
			>
				{busy ? t('my.withdrawing') : t('my.withdrawConfirm')}
			</button>
		</div>
	</div>
</dialog>

<style>
	.withdraw {
		max-height: 92dvh;
	}
	.withdraw::backdrop {
		background: rgb(12 19 34 / 0.45);
	}
	.withdraw[open] {
		animation: withdraw-in 0.2s ease-out;
	}
	@keyframes withdraw-in {
		from {
			transform: translateY(16px);
			opacity: 0;
		}
	}
</style>
