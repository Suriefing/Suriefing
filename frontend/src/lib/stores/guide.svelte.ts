import { load, save } from '#lib/utils/storage.ts';

/**
 * 이용 가이드 — 기기당 처음 한 번 자동으로 띄운다 (첫 방문 / 새 기기에서 첫 가입·로그인).
 * 마이 페이지에서 언제든 다시 열 수 있다.
 */
class Guide {
	open = $state(false);

	/** 세션 확인이 끝난 뒤 호출 (마지막 버튼을 로그인·프로필 상태에 맞추기 위해) */
	autoShow() {
		if (!load<boolean>('guide-seen', false)) this.open = true;
	}

	show() {
		this.open = true;
	}

	close() {
		this.open = false;
		save('guide-seen', true);
	}
}

export const guide = new Guide();
