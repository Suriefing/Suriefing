/*
 * 빌드 후 실행: 페이지마다 제목·설명·OG 태그를 바꾼 HTML 을 만든다 (npm run build 에 포함).
 *   build/index.html          → 홈 (다른 모든 경로의 SPA fallback 이기도 하다)
 *   build/meal/index.html 등 → 해당 페이지
 * 카카오톡·슬랙 등 링크 미리보기 봇은 JS 를 실행하지 않아, 이 정적 HTML 의 태그만 읽는다.
 * 앱 자체는 어느 HTML 로 들어와도 같은 SPA 로 동작한다.
 *
 * 검색엔진용 파일도 같이 만든다 (Google Search Console 에 sitemap.xml 을 등록한다):
 *   build/sitemap.xml  → seo-pages.js 에서 changefreq 가 있는 페이지
 *   build/robots.txt   → 사이트맵 위치 + 로그인 콜백 등 크롤링 제외
 *   noindex 페이지(로그인·마이·읽지 않은 공지)는 HTML 에 <meta name="robots" content="noindex">
 *
 * og:image·og:url·사이트맵은 절대 주소여야 해서 사이트 주소가 필요하다:
 *   SITE_URL(직접 지정) → Vercel 이 주는 VERCEL_PROJECT_PRODUCTION_URL → 기본 https://suriefing.com
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { PAGES } from '../src/lib/seo-pages.js';

const BUILD = 'build';
const DEFAULT_SITE = 'https://suriefing.com';
const site = (
	process.env.SITE_URL ||
	(process.env.VERCEL_PROJECT_PRODUCTION_URL
		? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
		: DEFAULT_SITE)
).replace(/\/$/, '');

const shell = readFileSync(join(BUILD, 'index.html'), 'utf8');

/** @param {string} s */
const escape = (s) =>
	s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/**
 * @param {string} html
 * @param {string} attr  name 또는 property
 * @param {string} key
 * @param {string} value
 */
function setMeta(html, attr, key, value) {
	const re = new RegExp(`(<meta ${attr}="${key}" content=")[^"]*(")`);
	if (!re.test(html)) throw new Error(`app.html 에 <meta ${attr}="${key}"> 가 없습니다`);
	return html.replace(re, `$1${escape(value)}$2`);
}

for (const [path, { title, description, noindex }] of Object.entries(PAGES)) {
	let html = shell.replace(/<title>[^<]*<\/title>/, `<title>${escape(title)}</title>`);
	html = setMeta(html, 'name', 'description', description);
	html = setMeta(html, 'property', 'og:title', title);
	html = setMeta(html, 'property', 'og:description', description);
	html = setMeta(html, 'property', 'og:url', site + path);
	html = setMeta(html, 'property', 'og:image', `${site}/og-image.png`);
	html = setMeta(html, 'name', 'twitter:title', title);
	html = setMeta(html, 'name', 'twitter:description', description);
	html = setMeta(html, 'name', 'twitter:image', `${site}/og-image.png`);
	if (noindex)
		html = html.replace('</head>', '\t<meta name="robots" content="noindex" />\n\t</head>');

	const file = path === '/' ? join(BUILD, 'index.html') : join(BUILD, path, 'index.html');
	mkdirSync(dirname(file), { recursive: true });
	writeFileSync(file, html);
}
/* ── 사이트맵·robots.txt ── */
const today = new Date().toISOString().slice(0, 10);
const urls = Object.entries(PAGES)
	.filter(([, meta]) => meta.changefreq && !meta.noindex)
	.map(
		([path, meta]) =>
			`  <url>\n    <loc>${site}${path}</loc>\n    <lastmod>${today}</lastmod>\n` +
			`    <changefreq>${meta.changefreq}</changefreq>\n    <priority>${meta.priority ?? 0.5}</priority>\n  </url>`
	);
writeFileSync(
	join(BUILD, 'sitemap.xml'),
	`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join('\n')}\n</urlset>\n`
);
writeFileSync(
	join(BUILD, 'robots.txt'),
	['User-agent: *', 'Disallow: /auth/', '', `Sitemap: ${site}/sitemap.xml`, ''].join('\n')
);

console.log(
	`seo-pages: 페이지 HTML ${Object.keys(PAGES).length}개, 사이트맵 ${urls.length}개 (${site})`
);
