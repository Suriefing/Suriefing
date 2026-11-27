<script lang="ts">
	let { class: className = '' }: { class?: string } = $props();
</script>

<div class="animate-pulse rounded-md bg-subtle {className}" aria-hidden="true"></div>
