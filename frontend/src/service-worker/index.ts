/*
 * PWA 서비스워커
 * - 빌드 결과물·정적 파일 precache → 오프라인에서도 앱 셸이 뜬다
 * - 페이지 이동: 네트워크 우선, 실패 시 캐시된 앱 셸(SPA fallback)
 * - API 요청은 가로채지 않는다 (다른 도메인)
 * - 푸시 알림 수신·클릭 처리 (발송은 백엔드)
 */
import { self } from '$app/service-worker';
import { immutable, assets } from '$app/manifest';
import { version } from '$app/env';

const CACHE = `suriefing-${version}`;
const SHELL = '/';
// 폰트 서브셋(수십 개)은 미리 받지 않고 쓰일 때 캐시한다
const PRECACHE = [
	SHELL,
	...immutable.map((f) => f.path).filter((p) => !p.endsWith('.woff2')),
	// 건물 도면 데이터(static/data, 수 MB)도 열어본 것만 캐시한다
	...assets.map((f) => f.path).filter((p) => !p.endsWith('-1024.png') && !p.startsWith('/data/'))
];

self.addEventListener('install', (event) => {
	event.waitUntil(
		caches
			.open(CACHE)
			.then((cache) => cache.addAll(PRECACHE))
			.then(() => self.skipWaiting())
	);
});

self.addEventListener('activate', (event) => {
	event.waitUntil(
		caches
			.keys()
			.then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
			.then(() => self.clients.claim())
	);
});

self.addEventListener('fetch', (event) => {
	const { request } = event;
	if (request.method !== 'GET') return;
	const url = new URL(request.url);
	if (url.origin !== self.location.origin) return; // API·지도 타일 등 외부 요청은 그대로

	// 페이지 이동 → 네트워크 우선, 오프라인이면 앱 셸
	if (request.mode === 'navigate') {
		event.respondWith(
			fetch(request).catch(async () => (await caches.match(SHELL)) ?? Response.error())
		);
		return;
	}

	// 정적 자산 → 캐시 우선
	event.respondWith(
		(async () => {
			const cached = await caches.match(request);
			if (cached) return cached;
			const res = await fetch(request);
			if (res.ok && res.type === 'basic') {
				const cache = await caches.open(CACHE);
				cache.put(request, res.clone());
			}
			return res;
		})()
	);
});

/* ── 푸시 알림 ───────────────────────────
 * 백엔드 payload: { title, body, url, tag }
 */
self.addEventListener('push', (event) => {
	let data: { title?: string; body?: string; url?: string; tag?: string };
	try {
		data = event.data?.json() ?? {};
	} catch {
		data = { body: event.data?.text() };
	}
	event.waitUntil(
		self.registration.showNotification(data.title ?? 'Suriefing', {
			body: data.body,
			// 같은 tag 의 알림은 겹쳐 쌓이지 않고 갱신된다
			tag: data.tag,
			// 알림 본문 옆 큰 아이콘: 컬러 로고 (절대 주소로 줘야 플랫폼마다 안정적으로 불러온다)
			icon: new URL('/round-logo/logo-192.png', self.location.origin).href,
			// 상태 표시줄의 작은 아이콘: Android 는 투명 배경의 흰색 단색 이미지만 제대로 그린다.
			// 컬러 로고를 넣으면 흰 사각형이나 기본 아이콘으로 바뀐다
			badge: new URL('/notification-badge.png', self.location.origin).href,
			data: { url: data.url ?? '/' }
		})
	);
});

self.addEventListener('notificationclick', (event) => {
	event.notification.close();
	const url: string = event.notification.data?.url ?? '/';
	event.waitUntil(
		self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clients) => {
			const open = clients.find((c) => new URL(c.url).origin === self.location.origin);
			if (open) {
				open.navigate(url);
				return open.focus();
			}
			return self.clients.openWindow(url);
		})
	);
});
