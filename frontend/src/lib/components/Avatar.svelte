<script lang="ts">
	// 프로필 사진(카카오) — 없거나 불러오지 못하면 닉네임 첫 글자
	import type { User } from '#lib/types.ts';

	let { user, class: className = '' }: { user: User; class?: string } = $props();

	let broken = $state(false);
	// 사진 주소가 바뀌면(다른 계정 로그인) 다시 시도한다
	$effect(() => {
		void user.profileImage;
		broken = false;
	});
</script>

{#if user.profileImage && !broken}
	<img
		src={user.profileImage}
		alt=""
		referrerpolicy="no-referrer"
		onerror={() => (broken = true)}
		class="shrink-0 rounded-full bg-subtle object-cover {className}"
	/>
{:else}
	<span
		class="flex shrink-0 items-center justify-center rounded-full bg-navy font-semibold text-white {className}"
		aria-hidden="true"
	>
		{user.nickname.slice(0, 1)}
	</span>
{/if}
