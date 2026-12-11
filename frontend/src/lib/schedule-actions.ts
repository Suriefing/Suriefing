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

/** 공지 안의 활동 → 내 일정 추가/취소 */
export async function toggleActivitySchedule(activity: NoticeActivity) {
	if (!session.authed) {
		toast.show(t('toast.loginForSchedule'), { label: t('common.login'), href: resolve('/login') });
		return;
	}
	try {
		const added = await schedule.toggleActivity(activity);
		toast.show(
			added ? t('toast.scheduleAdded') : t('toast.scheduleRemoved'),
			added ? { label: t('toast.view'), href: resolve('/schedule') } : undefined
		);
	} catch {
		toast.show(t('common.retryLater'));
	}
}
