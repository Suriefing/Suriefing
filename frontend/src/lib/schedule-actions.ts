import { resolve } from '$app/paths';
import { schedule } from '#lib/stores/schedule.svelte.ts';
import { session } from '#lib/stores/session.svelte.ts';
import { toast } from '#lib/stores/toast.svelte.ts';
import type { Notice, NoticeActivity } from '#lib/types.ts';
import { t } from '#lib/i18n/index.svelte.ts';

/** 공지 → 내 일정 추가/취소. 비로그인은 로그인 안내. */
export async function toggleNoticeSchedule(notice: Notice) {
	if (!session.authed) {
		toast.show(t('toast.loginForSchedule'), { label: t('common.login'), href: resolve('/login') });
		return;
	}
	try {
		const added = await schedule.toggleNotice(notice);
		toast.show(
			added ? t('toast.scheduleAdded') : t('toast.scheduleRemoved'),
			added ? { label: t('toast.view'), href: resolve('/schedule') } : undefined
		);
	} catch {
		toast.show(t('common.retryLater'));
	}
}

/** 이미 담은 활동의 세부 일정을 고른 줄로 바꾼다. 실패하면 false */
export async function changeActivitySessions(
	activity: NoticeActivity,
	sessionIds: string[]
): Promise<boolean> {
	try {
		await schedule.changeSessions(activity, sessionIds);
		toast.show(t('toast.scheduleChanged'), { label: t('toast.view'), href: resolve('/schedule') });
		return true;
	} catch {
		toast.show(t('common.retryLater'));
		return false;
	}
}

/**
 * 공지 안의 활동 → 내 일정 추가/취소. sessionIds 를 주면 그 세부 일정만 담는다.
 * 요청이 실패하면 false (세부 일정이 바뀌어 422 가 난 경우 등 — 화면이 공지를 다시 받는다)
 */
export async function toggleActivitySchedule(
	activity: NoticeActivity,
	sessionIds?: string[]
): Promise<boolean> {
	if (!session.authed) {
		toast.show(t('toast.loginForSchedule'), { label: t('common.login'), href: resolve('/login') });
		return true;
	}
	try {
		const added = await schedule.toggleActivity(activity, sessionIds);
		toast.show(
			added ? t('toast.scheduleAdded') : t('toast.scheduleRemoved'),
			added ? { label: t('toast.view'), href: resolve('/schedule') } : undefined
		);
		return true;
	} catch {
		toast.show(t('common.retryLater'));
		return false;
	}
}
