<script lang="ts">
	let { class: className = '' }: { class?: string } = $props();
</script>

<!-- 불러오는 중 자리 표시: 은은한 빛이 지나가는 shimmer (동작 줄이기 설정이면 정지) -->
<div
	class="skeleton relative overflow-hidden rounded-md bg-subtle {className}"
	aria-hidden="true"
></div>

<style>
	.skeleton::after {
		content: '';
		position: absolute;
		inset: 0;
		transform: translateX(-100%);
		background: linear-gradient(
			90deg,
			transparent,
			color-mix(in srgb, var(--surface) 55%, transparent),
			transparent
		);
		animation: shimmer 1.4s ease-in-out infinite;
	}
	@keyframes shimmer {
		to {
			transform: translateX(100%);
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.skeleton::after {
			animation: none;
			display: none;
		}
	}
</style>
