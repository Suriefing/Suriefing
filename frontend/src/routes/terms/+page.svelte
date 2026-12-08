<script lang="ts">
	import LegalPage from '#lib/components/LegalPage.svelte';
	import { PRIVACY } from '#lib/legal/privacy.ts';
	import { TERMS } from '#lib/legal/terms.ts';
</script>

<LegalPage doc={TERMS} other={{ href: '/privacy', label: PRIVACY.title }} />
