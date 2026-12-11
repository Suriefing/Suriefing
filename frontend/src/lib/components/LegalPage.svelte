<script lang="ts">
	import Seo from './Seo.svelte';
	import { resolve } from '$app/paths';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { CONTACT_EMAIL, EFFECTIVE, OPERATORS_TEXT } from '#lib/legal/info.ts';
	import type { LegalDoc } from '#lib/legal/types.ts';
	import { i18n, t } from '#lib/i18n/index.svelte.ts';

	/** 약관·처리방침 공통 화면. 법적 문서라 번역하지 않고 한국어 원문 그대로 보여준다 */
	let { doc, other }: { doc: LegalDoc; other: { href: '/terms' | '/privacy'; label: string } } =
		$props();

	const [y, m, d] = EFFECTIVE.split('-').map(Number);
</script>

<Seo title={`${doc.title} | Suriefing`} />

<div class="mx-auto w-full max-w-2xl md:px-8">
	<PageHeader title={doc.title} back={resolve('/my')} />

	<article class="px-4 pt-4 pb-16 md:px-0 md:pt-0">
		<p class="text-[13px] text-fg-3 tabular">
			시행일 {y}년 {m}월 {d}일 · 운영자 {OPERATORS_TEXT}
		</p>
		{#if i18n.lang === 'en'}
			<p class="mt-3 rounded-xl bg-subtle px-4 py-3 text-[13px] text-fg-2">
				{t('legal.koreanOnly')}
			</p>
		{/if}

		<div class="mt-5 space-y-3">
			{#each doc.intro as p, i (i)}
				<p class="text-[14.5px] leading-relaxed text-fg-2">{p}</p>
			{/each}
		</div>

		{#each doc.sections as s, i (i)}
			<section class="mt-9">
				<h2 class="text-[16px] font-bold tracking-tight">
					<span class="text-fg-3 tabular">{i + 1}.</span>
					{s.title}
				</h2>

				{#each s.paragraphs ?? [] as p, j (j)}
					<p class="mt-3 text-[14.5px] leading-relaxed text-fg-2">{p}</p>
				{/each}

				{#if s.items}
					<ul class="mt-3 space-y-2">
						{#each s.items as item, j (j)}
							<li class="flex gap-3 text-[14.5px] leading-relaxed text-fg-2">
								<span class="mt-[0.65em] size-1.5 shrink-0 rounded-full bg-fg-3"></span>
								<span>{item}</span>
							</li>
						{/each}
					</ul>
				{/if}

				{#if s.table}
					<div class="mt-3 overflow-x-auto rounded-xl border border-line">
						<table class="w-full min-w-[34rem] border-collapse text-left text-[13.5px]">
							<thead class="bg-subtle text-fg-2">
								<tr>
									{#each s.table.head as h (h)}
										<th class="px-3.5 py-2.5 font-semibold">{h}</th>
									{/each}
								</tr>
							</thead>
							<tbody class="divide-y divide-line">
								{#each s.table.rows as row, j (j)}
									<tr class="align-top">
										{#each row as cell, k (k)}
											<td
												class="px-3.5 py-3 leading-relaxed {k === 0
													? 'font-medium text-fg'
													: 'text-fg-2'}">{cell}</td
											>
										{/each}
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}

				{#if s.note}
					<p class="mt-3 text-[13.5px] leading-relaxed text-fg-3">{s.note}</p>
				{/if}
			</section>
		{/each}

		<section class="mt-10 border-t border-line pt-6">
			<h2 class="text-[15px] font-bold">부칙</h2>
			{#each doc.addendum as p, i (i)}
				<p class="mt-2 text-[14px] text-fg-2">{p}</p>
			{/each}
		</section>

		<div class="mt-8 flex flex-wrap gap-2">
			<!-- eslint-disable svelte/no-navigation-without-resolve -- mailto 링크 -->
			<a
				href="mailto:{CONTACT_EMAIL}?subject={encodeURIComponent(t('legal.mailSubject'))}"
				class="flex h-11 items-center rounded-xl bg-brand px-5 text-[14px] font-semibold text-on-brand hover:bg-brand-hover"
			>
				{t('legal.contact')} · {CONTACT_EMAIL}
			</a>
			<!-- eslint-enable svelte/no-navigation-without-resolve -->
			<a
				href={resolve(other.href)}
				class="flex h-11 items-center rounded-xl border border-line-strong bg-surface px-5 text-[14px] font-semibold text-fg-2 hover:text-fg"
			>
				{other.label}
			</a>
		</div>
	</article>
</div>
