import { untrack } from 'svelte';

/** 진행 중인 API 요청 수 — 화면 맨 위 로딩 표시줄(TopProgress)이 이걸 본다 */
class Loading {
	pending = $state(0);

	/**
	 * 요청은 대부분 화면의 $effect 안에서 시작된다. 거기서 `pending++` 를 그대로 하면
	 * 그 effect 가 pending 을 '읽은' 것으로 추적돼, 값이 바뀔 때마다 effect 가 다시 실행되는
	 * 무한 루프가 생긴다. 그래서 카운트 변경은 untrack 으로 추적에서 뺀다.
	 */
	async track<T>(work: Promise<T>): Promise<T> {
		untrack(() => this.pending++);
		try {
			return await work;
		} finally {
			untrack(() => this.pending--);
		}
	}
}

export const loading = new Loading();
