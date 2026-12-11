/*
 * 공지 알림(웹 푸시) 상태 — 마이의 알림 스위치와 홈의 '알림 켜기' 안내가 같이 쓴다.
 * 켜진 상태 = 서버 설정(notify_enabled) + 브라우저 권한 granted + 이 기기의 푸시 구독.
 * 서버 기본값이 켜짐이라 기기 구독을 따로 확인해야 한다.
 */
import { disablePush, enablePush, hasPushSubscription, pushSupported } from '#lib/push.ts';
import { session } from '#lib/stores/session.svelte.ts';
import { load, save } from '#lib/utils/storage.ts';

type Permission = NotificationPermission | 'unsupported';

const DISMISS_KEY = 'notify-prompt-dismissed';
/** 홈 안내를 닫으면 이 기간 동안 다시 띄우지 않는다 */
const DISMISS_DAYS = 14;

const readPermission = (): Permission =>
	pushSupported() ? Notification.permission : 'unsupported';

class NotifyState {
	permission = $state<Permission>('default');
	/** 이 기기의 푸시 구독 여부 (확인 전 null) */
	deviceSubscribed = $state<boolean | null>(null);
	busy = $state(false);
	dismissedAt = $state<number>(0);

	get on() {
		return (
			!!session.user?.settings.notifyEnabled &&
			this.permission === 'granted' &&
			this.deviceSubscribed === true
		);
	}

	/** 권한을 거부했거나 기기가 지원하지 않으면 켤 수 없다 */
	get blocked() {
		return this.permission === 'denied' || this.permission === 'unsupported';
	}

	/** 홈에 '알림 켜기' 안내를 띄울지: 로그인했고, 켤 수 있는데 꺼져 있고, 최근에 닫지 않았을 때 */
	get shouldPrompt() {
		return (
			session.authed &&
			this.deviceSubscribed !== null &&
			!this.on &&
			!this.blocked &&
			Date.now() - this.dismissedAt > DISMISS_DAYS * 86_400_000
		);
	}

	async refresh() {
		this.permission = readPermission();
		this.dismissedAt = load<number>(DISMISS_KEY, 0);
		this.deviceSubscribed = await hasPushSubscription();
	}

	/** 실패하면 예외 (권한 거부 등) */
	async enable() {
		this.busy = true;
		try {
			await enablePush();
			this.deviceSubscribed = true;
		} finally {
			this.permission = readPermission();
			this.busy = false;
		}
	}

	async disable() {
		this.busy = true;
		try {
			await disablePush();
			this.deviceSubscribed = false;
		} finally {
			this.permission = readPermission();
			this.busy = false;
		}
	}

	dismissPrompt() {
		this.dismissedAt = Date.now();
		save(DISMISS_KEY, this.dismissedAt);
	}
}

export const notify = new NotifyState();
