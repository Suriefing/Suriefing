/*
 * 웹 푸시 구독 (백엔드 03_API명세 '푸시 구독 (프론트)')
 *  1. GET /push/vapid-key → public_key
 *  2. registration.pushManager.subscribe({ userVisibleOnly, applicationServerKey })
 *  3. subscription.toJSON() 을 POST /push/subscriptions
 * 알림을 받는 쪽(push 이벤트)은 service-worker/index.ts.
 */
import { api } from '#lib/api/index.ts';
import { session } from '#lib/stores/session.svelte.ts';

export const pushSupported = () =>
	typeof window !== 'undefined' &&
	'Notification' in window &&
	'serviceWorker' in navigator &&
	'PushManager' in window;

function urlBase64ToUint8Array(base64: string): Uint8Array<ArrayBuffer> {
	const padded = (base64 + '='.repeat((4 - (base64.length % 4)) % 4))
		.replace(/-/g, '+')
		.replace(/_/g, '/');
	const raw = atob(padded);
	const out = new Uint8Array(new ArrayBuffer(raw.length));
	for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
	return out;
}

/** 서비스워커가 준비될 때까지 기다린다 (등록이 안 된 환경에서 영원히 멈추지 않게 제한 시간을 둔다) */
async function registration(): Promise<ServiceWorkerRegistration> {
	const reg = await Promise.race([
		navigator.serviceWorker.ready,
		new Promise<never>((_, reject) => setTimeout(() => reject(new Error('sw-timeout')), 8000))
	]);
	return reg;
}

/** 이 기기(브라우저)에 푸시 구독이 있는지. 서버 설정(notify_enabled)은 기본값이 켜짐이라 기기 상태를 따로 봐야 한다 */
export async function hasPushSubscription(): Promise<boolean> {
	if (!pushSupported()) return false;
	try {
		return !!(await (await registration()).pushManager.getSubscription());
	} catch {
		return false;
	}
}

/** 알림 권한 요청 → 구독 → 서버에 등록 → 설정(notify_enabled) 켜기. 실패하면 예외 */
export async function enablePush(): Promise<void> {
	if (!pushSupported()) throw new Error('unsupported');
	const permission = await Notification.requestPermission();
	if (permission !== 'granted') throw new Error('denied');

	const reg = await registration();
	const key = await api.getVapidKey();
	const subscription =
		(await reg.pushManager.getSubscription()) ??
		(await reg.pushManager.subscribe({
			userVisibleOnly: true,
			applicationServerKey: urlBase64ToUint8Array(key)
		}));
	await api.subscribePush(subscription.toJSON());
	await session.updateSettings({ notifyEnabled: true });
}

/** 이 기기(브라우저)의 푸시 구독만 지운다. 서버 쪽 구독은 회원 탈퇴로 함께 삭제된다 */
export async function forgetDevicePush(): Promise<void> {
	if (!pushSupported()) return;
	try {
		await (await (await registration()).pushManager.getSubscription())?.unsubscribe();
	} catch {
		/* 구독이 없거나 서비스 워커가 없으면 지울 것이 없다 */
	}
}

/** 이 기기의 구독을 서버와 브라우저에서 지우고 설정(notify_enabled) 끄기 */
export async function disablePush(): Promise<void> {
	if (pushSupported()) {
		const subscription = await (await registration()).pushManager.getSubscription();
		if (subscription) {
			await api.unsubscribePush(subscription.endpoint).catch(() => {});
			await subscription.unsubscribe();
		}
	}
	await session.updateSettings({ notifyEnabled: false });
}
