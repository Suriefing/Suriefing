<script lang="ts">
	/**
	 * 세부 일정 줄의 구분 이름 ('1차', '2회차', 공연 이름 등) — 일정 제목 옆에 작게 덧붙인다.
	 * 이름이 없으면(건물별 일정표 등) 아무것도 그리지 않는다
	 */
	let { label, class: cls = '' }: { label?: string; class?: string } = $props();
</script>

{#if label}
	<span
		class="max-w-[9rem] shrink-0 truncate rounded bg-subtle px-1.5 py-px text-[11px] font-semibold text-fg-3 {cls}"
		>{label}</span
	>
{/if}
