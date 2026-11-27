/*
 * 도면 라벨 겹침 해소 — 원래 위치(방 안)에서 가장 가까운, 다른 라벨과 겹치지 않는 자리를 찾는다.
 * 위아래·좌우로 조금씩 비켜 보며 가까운 순으로 찾고, 빈자리가 없으면 가장 덜 겹치는 자리를 쓴다.
 * 도면 밖으로는 나가지 않는다.
 */

export interface LabelBox {
	id: string;
	/** 원래 위치 (라벨 왼쪽 위, px) */
	x: number;
	y: number;
	w: number;
	h: number;
}

export interface Placed {
	left: number;
	top: number;
}

const GAP = 2;

const overlaps = (a: Placed & { w: number; h: number }, b: Placed & { w: number; h: number }) =>
	a.left < b.left + b.w + GAP &&
	b.left < a.left + a.w + GAP &&
	a.top < b.top + b.h + GAP &&
	b.top < a.top + a.h + GAP;

export function layoutLabels(
	boxes: LabelBox[],
	bounds: { width: number; height: number }
): Record<string, Placed> {
	const clampX = (x: number, w: number) => Math.max(0, Math.min(x, bounds.width - w));
	const clampY = (y: number, h: number) => Math.max(0, Math.min(y, bounds.height - h));

	// 위에서 아래, 왼쪽에서 오른쪽 순으로 자리 잡기
	const order = [...boxes].sort((a, b) => a.y - b.y || a.x - b.x);
	const placed: (Placed & { w: number; h: number })[] = [];
	const result: Record<string, Placed> = {};

	for (const b of order) {
		const step = b.h + GAP;
		const candidates: { dx: number; dy: number }[] = [];
		for (let ky = -10; ky <= 10; ky++) {
			for (let kx = -4; kx <= 4; kx++) {
				candidates.push({ dx: (b.w / 2) * kx, dy: step * ky });
			}
		}
		// 가까운 자리부터 (가로 이동은 조금 더 멀게 친다 — 같은 방 줄에 남는 편이 자연스럽다)
		const cost = (c: { dx: number; dy: number }) => Math.hypot(c.dx * 1.5, c.dy);
		candidates.sort((p, q) => cost(p) - cost(q));

		let best: Placed | null = null;
		let bestHits = Infinity;
		for (const c of candidates) {
			const cand = { left: clampX(b.x + c.dx, b.w), top: clampY(b.y + c.dy, b.h), w: b.w, h: b.h };
			const hits = placed.filter((p) => overlaps(cand, p)).length;
			if (hits < bestHits) {
				best = cand;
				bestHits = hits;
				if (hits === 0) break;
			}
		}
		// 빈자리가 없으면 가장 덜 겹치는 자리
		const final = best ?? { left: clampX(b.x, b.w), top: clampY(b.y, b.h) };
		placed.push({ ...final, w: b.w, h: b.h });
		result[b.id] = { left: final.left, top: final.top };
	}
	return result;
}
