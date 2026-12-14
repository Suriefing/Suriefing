<script lang="ts">
	import { goto } from '$app/navigation';
	import { asset, resolve } from '$app/paths';
	import { GUIDE_CHANNEL_KEYS } from '#lib/constants.ts';
	import { t } from '#lib/i18n/index.svelte.ts';
	import { guide } from '#lib/stores/guide.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { swipe } from '#lib/actions/swipe.ts';
	import Icon from './Icon.svelte';
	import Modal from './Modal.svelte';

	const STEPS = [1, 2, 3, 4] as const;

	let step = $state(0);

	const last = $derived(step === STEPS.length - 1);
	// 막 가입해서 프로필이 비어 있으면 마지막 버튼을 '내 정보 설정하기'로
	const needsProfile = $derived(session.authed && !session.user?.profile);

	// 열 때마다 첫 단계부터
	$effect(() => {
		if (guide.open) step = 0;
	});

	const next = () => {
		if (!last) step++;
	};
	const prev = () => {
		if (step > 0) step--;
	};

	function finish() {
		guide.close();
		if (needsProfile) goto(resolve('/my'));
	}
</script>

<Modal open={guide.open} onclose={() => guide.close()} labelledby="guide-title">
	<!-- 좌우로 밀어서 단계를 넘길 수 있다 -->
	<div use:swipe={{ onleft: next, onright: prev }}>
		<!-- 마지막 단계에서도 건너뛰기 자리는 남겨 둬서 창 높이가 바뀌지 않게 한다 -->
		<div class="flex h-8 items-center justify-between">
			<p class="text-[12.5px] font-semibold text-fg-3 tabular">
				{t('guide.label')} · {t('guide.step', { i: step + 1, n: STEPS.length })}
			</p>
			<button
				type="button"
				onclick={() => guide.close()}
				class="-mr-2 h-8 rounded-lg px-2 text-[13.5px] font-medium text-fg-3 hover:text-fg-2 {last
					? 'invisible'
					: ''}"
				tabindex={last ? -1 : undefined}
			>
				{t('guide.skip')}
			</button>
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

		<!-- 모든 단계 문구를 한 칸에 겹쳐 두고 현재 단계만 보여준다 → 가장 긴 문구 높이로 고정돼 창 크기가 바뀌지 않는다 -->
		<div class="mt-6 grid">
			{#each STEPS as s, i (s)}
				<div
					class="[grid-area:1/1] {i === step ? '' : 'invisible'}"
					aria-hidden={i === step ? undefined : 'true'}
				>
					<h2
						id={i === step ? 'guide-title' : undefined}
						class="text-[20px] leading-snug font-bold tracking-tight"
					>
						{t(`guide.${s}.title`)}
					</h2>
					<p class="mt-2 text-[14.5px] leading-relaxed text-fg-2">{t(`guide.${s}.body`)}</p>
				</div>
			{/each}
		</div>

		<!-- 가운데 단계 점, 양옆에 이전·다음 화살표. 양쪽 칸 너비를 같게(1fr) 둬서 점이 항상 가운데에 온다 -->
		<div class="mt-5 grid grid-cols-[1fr_auto_1fr] items-center gap-3">
			<div class="flex justify-start">
				<!-- 첫 단계의 이전 버튼은 자리만 남긴다 -->
				<button
					type="button"
					onclick={prev}
					aria-label={t('guide.prev')}
					class="flex size-11 items-center justify-center rounded-full border border-line-strong text-fg-2 transition-colors hover:text-fg {step ===
					0
						? 'invisible'
						: ''}"
					tabindex={step === 0 ? -1 : undefined}
				>
					<Icon name="arrow-left" size={19} />
				</button>
			</div>
			<div class="flex gap-1.5" aria-hidden="true">
				{#each STEPS as s, i (s)}
					<span
						class="h-1.5 rounded-full transition-all {i === step
							? 'w-5 bg-brand'
							: 'w-1.5 bg-line-strong'}"
					></span>
				{/each}
			</div>
			<div class="flex justify-end">
				{#if last}
					<button
						type="button"
						onclick={finish}
						class="h-11 rounded-full bg-brand px-5 text-[14.5px] font-semibold whitespace-nowrap text-on-brand hover:bg-brand-hover"
					>
						{needsProfile ? t('guide.setupProfile') : t('guide.start')}
					</button>
				{:else}
					<button
						type="button"
						onclick={next}
						aria-label={t('guide.next')}
						class="flex size-11 items-center justify-center rounded-full bg-brand text-on-brand transition-colors hover:bg-brand-hover"
					>
						<Icon name="arrow-right" size={19} />
					</button>
				{/if}
			</div>
		</div>
	</div>
</Modal>
