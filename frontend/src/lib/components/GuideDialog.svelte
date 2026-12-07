<script lang="ts">
	import { goto } from '$app/navigation';
	import { asset, resolve } from '$app/paths';
	import { GUIDE_CHANNEL_KEYS } from '#lib/constants.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import { guide } from '#lib/stores/guide.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';

	const STEPS = [1, 2, 3, 4] as const;

	let dialog: HTMLDialogElement;
	let step = $state(0);

	const last = $derived(step === STEPS.length - 1);
	// 막 가입해서 프로필이 비어 있으면 마지막 버튼을 '내 정보 설정하기'로
	const needsProfile = $derived(session.authed && !session.user?.profile);

	$effect(() => {
		if (guide.open && !dialog.open) {
			step = 0;
			dialog.showModal();
			// 첫 버튼에 포커스 링이 뜨지 않도록 대화상자 자체에 포커스
			dialog.focus();
		} else if (!guide.open && dialog.open) {
			dialog.close();
		}
	});

	function finish() {
		guide.close();
		if (needsProfile) goto(resolve('/my'));
	}
</script>

<!-- 모바일: 하단 시트 / 태블릿·PC: 가운데 대화상자 -->
<dialog
	bind:this={dialog}
	onclose={() => guide.open && guide.close()}
	aria-labelledby="guide-title"
	tabindex="-1"
	class="guide m-0 mt-auto w-full max-w-none rounded-t-3xl bg-surface p-0 text-fg outline-none md:m-auto md:max-w-md md:rounded-3xl"
>
	<div class="px-6 pt-6 pb-[calc(1.25rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-7">
		<div class="flex items-center justify-between">
			<p class="text-[12.5px] font-semibold text-fg-3 tabular">
				{t('guide.label')} · {t('guide.step', { i: step + 1, n: STEPS.length })}
			</p>
			{#if !last}
				<button
					type="button"
					onclick={() => guide.close()}
					class="-mr-2 rounded-lg px-2 py-1 text-[13.5px] font-medium text-fg-3 hover:text-fg-2"
				>
					{t('guide.skip')}
				</button>
			{/if}
		</div>

		<!-- 단계별 미니 화면 -->
		<div
			class="mt-5 flex h-40 items-center justify-center overflow-hidden rounded-2xl bg-subtle px-5"
			aria-hidden="true"
		>
			{#if step === 0}
				<div class="flex flex-col items-center gap-4">
					<img src={asset('logo.svg')} alt="" width="44" height="44" class="size-11" />
					<div class="flex max-w-[16rem] flex-wrap justify-center gap-1.5">
						{#each GUIDE_CHANNEL_KEYS as id (id)}
							<span
								class="rounded-full border border-line bg-surface px-2.5 py-0.5 text-[11.5px] font-medium text-fg-2"
								>{t(`channelKey.${id}`)}</span
							>
						{/each}
					</div>
				</div>
			{:else if step === 1}
				<div class="w-full max-w-[17rem] space-y-2">
					<div class="rounded-xl bg-surface px-3.5 py-3">
						<span
							class="rounded border border-line-strong px-1.5 text-[10.5px] leading-5 font-semibold"
							>{t('notice.forYou')}</span
						>
						<div class="mt-2 h-2.5 w-4/5 rounded bg-fg/80"></div>
						<div class="mt-1.5 h-2 w-3/5 rounded bg-fg-3/50"></div>
					</div>
					<div class="rounded-xl bg-surface px-3.5 py-3 opacity-80">
						<div class="h-2.5 w-3/4 rounded bg-fg-3/60"></div>
						<div class="mt-1.5 h-2 w-1/2 rounded bg-fg-3/30"></div>
					</div>
				</div>
			{:else if step === 2}
				<div class="flex items-center gap-4">
					<span
						class="rounded-full border border-line-strong bg-surface px-3 py-1 text-[12px] font-medium text-fg-2"
						>+ {t('notice.chipAdd')}</span
					>
					<span class="h-px w-8 bg-line-strong"></span>
					<div class="grid grid-cols-5 gap-1 rounded-xl bg-surface p-2.5">
						{#each { length: 15 }, i (i)}
							<span
								class="flex size-5 items-center justify-center rounded text-[9px] text-fg-3 tabular"
								class:bg-brand={i === 8}
								class:text-on-brand={i === 8}>{i + 10}</span
							>
						{/each}
					</div>
				</div>
			{:else}
				<div class="relative h-full w-full">
					<span class="absolute top-8 left-10 size-3 rounded-full border-2 border-white bg-navy"
					></span>
					<span class="absolute right-12 bottom-9 size-3 rounded-full border-2 border-white bg-navy"
					></span>
					<div
						class="absolute top-1/2 left-1/2 flex -translate-x-1/2 -translate-y-1/2 flex-col items-center gap-1.5"
					>
						<span class="size-4 rounded-full border-[3px] border-white bg-cyan shadow"></span>
						<span class="rounded-full bg-brand px-3 py-1 text-[11.5px] font-semibold text-on-brand"
							>{t('map.following')}</span
						>
					</div>
				</div>
			{/if}
		</div>

		<h2 id="guide-title" class="mt-6 text-[20px] leading-snug font-bold tracking-tight">
			{t(`guide.${STEPS[step]}.title`)}
		</h2>
		<p class="mt-2 min-h-[4.5em] text-[14.5px] leading-relaxed text-fg-2">
			{t(`guide.${STEPS[step]}.body`)}
		</p>

		<div class="mt-5 flex items-center justify-between gap-3">
			<div class="flex gap-1.5" aria-hidden="true">
				{#each STEPS as s, i (s)}
					<span
						class="h-1.5 rounded-full transition-all {i === step
							? 'w-5 bg-brand'
							: 'w-1.5 bg-line-strong'}"
					></span>
				{/each}
			</div>
			<div class="flex gap-2">
				{#if step > 0}
					<button
						type="button"
						onclick={() => step--}
						class="h-11 rounded-xl px-4 text-[14.5px] font-medium text-fg-2 hover:bg-subtle"
					>
						{t('guide.prev')}
					</button>
				{/if}
				{#if last}
					<button
						type="button"
						onclick={finish}
						class="h-11 rounded-xl bg-brand px-5 text-[14.5px] font-semibold text-on-brand hover:bg-brand-hover"
					>
						{needsProfile ? t('guide.setupProfile') : t('guide.start')}
					</button>
				{:else}
					<button
						type="button"
						onclick={() => step++}
						class="h-11 rounded-xl bg-brand px-5 text-[14.5px] font-semibold text-on-brand hover:bg-brand-hover"
					>
						{t('guide.next')}
					</button>
				{/if}
			</div>
		</div>
	</div>
</dialog>

<style>
	.guide {
		max-height: 92dvh;
	}
	.guide::backdrop {
		background: rgb(12 19 34 / 0.45);
	}
	.guide[open] {
		animation: guide-in 0.22s ease-out;
	}
	@keyframes guide-in {
		from {
			transform: translateY(16px);
			opacity: 0;
		}
	}
</style>
