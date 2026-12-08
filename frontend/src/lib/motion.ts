/*
 * 애니메이션 공통 — 짧고 절제된 움직임만 쓴다.
 * '동작 줄이기'(prefers-reduced-motion) 설정이면 모두 즉시 표시한다.
 */
import { cubicOut } from 'svelte/easing';
import { prefersReducedMotion } from 'svelte/motion';
import type { TransitionConfig } from 'svelte/transition';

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

/** 목록에서 i 번째 항목의 지연 시간 — 앞쪽 몇 개만 차례로, 나머지는 함께 (너무 길어지지 않게) */
export const stagger = (i: number, step = 30, max = 8) => Math.min(i, max) * step;
