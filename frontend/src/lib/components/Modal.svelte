<script lang="ts">
	/*
	 * 공통 대화상자 — 모바일: 하단 시트 / 태블릿·PC: 가운데 창
	 * - 바깥(어두운 배경)을 누르거나 Esc 를 누르면 닫힌다 (dismissible=false 면 막는다: 처리 중일 때 등)
	 * - 열고 닫는 건 open prop 으로, 닫힘 요청은 onclose 로 알린다
	 */
	import type { Snippet } from 'svelte';

	interface Props {
		open: boolean;
		onclose: () => void;
		/** 제목 요소 id (aria-labelledby) */
		labelledby: string;
		dismissible?: boolean;
		/** 태블릿·PC 에서의 최대 너비 클래스 */
		width?: string;
		children: Snippet;
	}

	let {
		open,
		onclose,
		labelledby,
		dismissible = true,
		width = 'md:max-w-md',
		children
	}: Props = $props();

	let dialog: HTMLDialogElement;
	/** 바깥에서 누르기 시작한 경우만 닫는다 (안에서 드래그해 바깥에서 뗀 경우는 무시) */
	let downOnBackdrop = false;

	$effect(() => {
		if (open && !dialog.open) {
			dialog.showModal();
			// 첫 버튼에 포커스 링이 뜨지 않도록 대화상자 자체에 포커스
			dialog.focus();
		} else if (!open && dialog.open) {
			dialog.close();
		}
	});
</script>

<dialog
	bind:this={dialog}
	aria-labelledby={labelledby}
	tabindex="-1"
	onclose={() => open && onclose()}
	oncancel={(e) => {
		e.preventDefault();
		if (dismissible) onclose();
	}}
	onpointerdown={(e) => (downOnBackdrop = e.target === dialog)}
	onclick={(e) => {
		if (e.target === dialog && downOnBackdrop && dismissible) onclose();
		downOnBackdrop = false;
	}}
	class="modal m-0 mt-auto w-full max-w-none rounded-t-3xl bg-surface p-0 text-fg outline-none md:m-auto md:rounded-3xl {width}"
>
	<div class="px-6 pt-6 pb-[calc(1.25rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-7">
		{@render children()}
	</div>
</dialog>

<style>
	.modal {
		max-height: 92dvh;
	}
	.modal::backdrop {
		background: rgb(6 10 20 / 0.5);
	}
	.modal[open] {
		animation: modal-in 0.2s ease-out;
	}
	@keyframes modal-in {
		from {
			transform: translateY(16px);
			opacity: 0;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.modal[open] {
			animation: none;
		}
	}
</style>
