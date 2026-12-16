/*
 * 애니메이션 공통 — 짧고 절제된 움직임만 쓴다.
 * '동작 줄이기'(prefers-reduced-motion) 설정이면 모두 즉시 표시한다.
 */
import { cubicOut } from 'svelte/easing';
import { prefersReducedMotion } from 'svelte/motion';
import { slide, type TransitionConfig } from 'svelte/transition';

/** 아래에서 살짝 떠오르며 나타난다 (목록 항목·카드 등장) */
export function rise(
	_node: Element,
	{ delay = 0, duration = 220, y = 6 }: { delay?: number; duration?: number; y?: number } = {}
): TransitionConfig {
	if (prefersReducedMotion.current) return { duration: 0 };
	return {
		delay,
		duration,
		easing: cubicOut,
		css: (t, u) => `opacity: ${t}; transform: translateY(${u * y}px)`
	};
}

/** 높이가 접혔다 펼쳐진다 (필터 영역 등) — 동작 줄이기면 바로 */
export function reveal(
	node: Element,
	{ duration = 200 }: { duration?: number } = {}
): TransitionConfig {
	if (prefersReducedMotion.current) return { duration: 0 };
	return slide(node, { duration, easing: cubicOut });
}

/** 제자리에서 살짝 나타난다 (같은 줄에 붙는 버튼 등) — 동작 줄이기면 바로 */
export function appear(
	_node: Element,
	{ duration = 150 }: { duration?: number } = {}
): TransitionConfig {
	if (prefersReducedMotion.current) return { duration: 0 };
	return { duration, css: (t) => `opacity: ${t}` };
}

/** 목록에서 i 번째 항목의 지연 시간 — 앞쪽 몇 개만 차례로, 나머지는 함께 (너무 길어지지 않게) */
export const stagger = (i: number, step = 30, max = 8) => Math.min(i, max) * step;
