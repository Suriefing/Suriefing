/*
 * 공지 별표 저장 — 공지 목록·상세의 별 버튼과 홈 '저장한 공지만' 필터가 같이 쓴다.
 * 서버 값(공지의 bookmarked)에 이번 방문에서 바꾼 것을 덮어 보여준다 (누르는 즉시 반영, 실패하면 되돌림)
 */
import { resolve } from '$app/paths';
import { api } from '#lib/api/index.ts';
import { t } from '#lib/i18n/index.svelte.ts';
import { session } from '#lib/stores/session.svelte.ts';
import { toast } from '#lib/stores/toast.svelte.ts';
import type { Notice } from '#lib/types.ts';

class Bookmarks {
	/** 공지 id → 저장 여부 (이번 방문에서 바꾼 것) */
	#overrides = $state<Record<string, boolean>>({});

	isBookmarked(notice: Notice): boolean {
		return notice.id in this.#overrides ? this.#overrides[notice.id] : !!notice.bookmarked;
	}

	async toggle(notice: Notice) {
		if (!session.authed) {
			toast.show(t('bookmark.needLogin'), { label: t('common.login'), href: resolve('/login') });
			return;
		}
		const on = !this.isBookmarked(notice);
		this.#overrides[notice.id] = on;
		try {
			await api.setBookmark(notice.id, on);
			toast.show(on ? t('bookmark.saved') : t('bookmark.removed'));
		} catch {
			this.#overrides[notice.id] = !on;
			toast.show(t('common.retryLater'));
		}
	}

	/** 로그인·로그아웃으로 사용자가 바뀌었을 때 */
	reset() {
		this.#overrides = {};
	}
}

export const bookmarks = new Bookmarks();
