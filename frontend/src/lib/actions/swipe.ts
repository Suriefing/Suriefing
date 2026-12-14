/*
 * 좌우 스와이프 — 이용 가이드(다음·이전 단계), 학식(다음·이전 날), 달력(다음·이전 달)이 쓴다.
 *   <div use:swipe={{ onleft: next, onright: prev }}>
 * 손가락(터치·펜)으로 가로로 충분히(48px) 밀었을 때만 반응하고, 세로 스크롤 중이면 무시한다.
 * 마우스 드래그는 글자 선택과 겹쳐서 받지 않는다 (PC 는 화살표 버튼으로 넘긴다).
 */
import type { Action } from 'svelte/action';

interface SwipeOptions {
	/** 왼쪽으로 밀었을 때 (보통 '다음') */
	onleft?: () => void;
	/** 오른쪽으로 밀었을 때 (보통 '이전') */
	onright?: () => void;
	/** 반응하는 최소 가로 이동 거리(px) */
	threshold?: number;
}

export const swipe: Action<HTMLElement, SwipeOptions> = (node, initial) => {
	let options = initial;
	let start: { x: number; y: number; id: number } | null = null;

	function down(e: PointerEvent) {
		if (e.pointerType === 'mouse' || !e.isPrimary) return;
		start = { x: e.clientX, y: e.clientY, id: e.pointerId };
	}

	function up(e: PointerEvent) {
		if (!start || e.pointerId !== start.id) return;
		const dx = e.clientX - start.x;
		const dy = e.clientY - start.y;
		start = null;
		const threshold = options.threshold ?? 48;
		// 가로 이동이 세로보다 확실히 클 때만 (세로 스크롤과 구분)
		if (Math.abs(dx) < threshold || Math.abs(dx) < Math.abs(dy) * 1.5) return;
		if (dx < 0) options.onleft?.();
		else options.onright?.();
	}

	function cancel() {
		start = null;
	}

	node.addEventListener('pointerdown', down);
	node.addEventListener('pointerup', up);
	node.addEventListener('pointercancel', cancel);
	// 세로 스크롤·확대는 브라우저에 맡기고 가로 제스처만 받는다
	const prevTouchAction = node.style.touchAction;
	node.style.touchAction = 'pan-y pinch-zoom';

	return {
		update(next) {
			options = next;
		},
		destroy() {
			node.removeEventListener('pointerdown', down);
			node.removeEventListener('pointerup', up);
			node.removeEventListener('pointercancel', cancel);
			node.style.touchAction = prevTouchAction;
		}
	};
};
