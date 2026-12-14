/*
 * Vercel Routing Middleware — 공지 상세(/notices/:id) 링크 미리보기
 *
 * 이 앱은 SPA 라 카카오톡·슬랙 같은 링크 미리보기 봇은 JS 를 실행하지 않고 HTML 의 meta 태그만 읽는다.
 * 다른 페이지는 빌드 때 페이지별 HTML 을 만들지만(scripts/seo-pages.js), 공지는 수가 많고 계속 늘어서
 * **봇이 공지 주소를 열 때만** 백엔드에서 공지를 받아 제목·요약을 태그에 넣어 돌려준다.
 * 사람(일반 브라우저)이 열 때는 아무것도 하지 않는다 (속도·백엔드 부담 없음).
 * 실패하면(백엔드 응답 없음 등) 그냥 원래 HTML 로 넘어간다.
 */

export const config = { matcher: '/notices/:id' };

/** 링크 미리보기·검색 봇 */
const BOT =
	/kakaotalk|facebookexternalhit|facebot|slackbot|twitterbot|discordbot|telegrambot|linkedinbot|whatsapp|line\/|yeti|daum|googlebot|bingbot|applebot/i;

const API = 'https://api.suriefing.com';
const DEFAULT_DESCRIPTION = '흩어진 수원대학교 공지를 한곳에서, 한 줄 요약으로.';

/** @param {string} s */
const escape = (s) =>
	s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/**
 * @param {string} html
 * @param {string} attr
 * @param {string} key
 * @param {string} value
 */
const setMeta = (html, attr, key, value) =>
	html.replace(new RegExp(`(<meta ${attr}="${key}" content=")[^"]*(")`), `$1${escape(value)}$2`);

/** @param {Request} request */
export default async function middleware(request) {
	if (!BOT.test(request.headers.get('user-agent') ?? '')) return;
	const url = new URL(request.url);
	const id = url.pathname.split('/')[2];
	if (!/^\d+$/.test(id)) return;

	try {
		const [shell, res] = await Promise.all([
			fetch(new URL('/index.html', url)),
			fetch(`${API}/posts/${id}`, { signal: AbortSignal.timeout(2500) })
		]);
		if (!shell.ok || !res.ok) return;
		/** @type {{ title: string; summary: string | null }} */
		const post = await res.json();
		const title = `공지 | ${post.title}`;
		const description = (post.summary || DEFAULT_DESCRIPTION).slice(0, 200);

		let html = await shell.text();
		html = html.replace(/<title>[^<]*<\/title>/, `<title>${escape(title)}</title>`);
		html = setMeta(html, 'name', 'description', description);
		html = setMeta(html, 'property', 'og:type', 'article');
		html = setMeta(html, 'property', 'og:title', title);
		html = setMeta(html, 'property', 'og:description', description);
		html = setMeta(html, 'property', 'og:url', url.origin + url.pathname);
		html = setMeta(html, 'name', 'twitter:title', title);
		html = setMeta(html, 'name', 'twitter:description', description);
		return new Response(html, {
			headers: {
				'content-type': 'text/html; charset=utf-8',
				'cache-control': 'public, max-age=0, s-maxage=600'
			}
		});
	} catch {
		return;
	}
}
