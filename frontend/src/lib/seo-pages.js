/*
 * 페이지별 검색·공유(OG) 정보 — 화면(Seo.svelte)과 빌드 후 스크립트(scripts/seo-pages.js)가 같이 쓴다.
 * 이 앱은 SPA 라 카카오톡·슬랙 같은 링크 미리보기 봇은 JS 를 실행하지 않고 HTML 만 읽는다.
 * 그래서 빌드 후 스크립트가 아래 페이지마다 제목·설명을 바꾼 HTML(build/<경로>/index.html)을 따로 만든다.
 * 노드에서 바로 읽어야 해서 TS 가 아닌 JS 다.
 */

export const SITE_NAME = 'Suriefing';
export const DEFAULT_DESCRIPTION = '흩어진 수원대학교 공지를 한곳에서, 한 줄 요약으로.';

/**
 * @typedef {object} PageMeta
 * @property {string} title
 * @property {string} description
 * @property {'daily' | 'weekly' | 'monthly' | 'yearly'} [changefreq] 사이트맵에 넣는 페이지 (검색 노출 대상)
 * @property {number} [priority] 사이트맵 우선순위 (0~1)
 * @property {boolean} [noindex] 검색에 노출하지 않는 페이지 (로그인·개인 화면) — 사이트맵에서 빼고 noindex
 */

/** @type {Record<string, PageMeta>} 키는 경로. 미리보기 문구라 한국어로만 둔다 */
export const PAGES = {
	'/': { title: SITE_NAME, description: DEFAULT_DESCRIPTION, changefreq: 'daily', priority: 1 },
	'/notices': {
		title: `읽지 않은 공지 | ${SITE_NAME}`,
		description: '최근 일주일 동안 올라온 수원대 공지 중 아직 읽지 않은 공지만 모아 봐요.',
		noindex: true
	},
	'/meal': {
		title: `학식 | ${SITE_NAME}`,
		description: '수원대 학생식당·교직원식당의 이번 주 식단과 가격을 한눈에.',
		changefreq: 'daily',
		priority: 0.8
	},
	'/schedule': {
		title: `일정 | ${SITE_NAME}`,
		description: '공지에서 담은 마감일과 수원대 학사 일정을 한 달력에서.',
		changefreq: 'weekly',
		priority: 0.6
	},
	'/map': {
		title: `캠퍼스맵 | ${SITE_NAME}`,
		description:
			'수원대 건물 위치와 층별 강의실 안내. 자주 가는 건물을 팔로우해 관련 공지를 받아요.',
		changefreq: 'monthly',
		priority: 0.6
	},
	'/my': {
		title: `마이 | ${SITE_NAME}`,
		description: '학년·전공 등 내 정보와 알림·테마·언어 설정.',
		noindex: true
	},
	'/login': {
		title: `로그인 | ${SITE_NAME}`,
		description: '카카오로 로그인하고 나에게 맞는 수원대 공지부터 받아 보세요.',
		noindex: true
	},
	'/terms': {
		title: `이용약관 | ${SITE_NAME}`,
		description: 'Suriefing 서비스 이용약관.',
		changefreq: 'yearly',
		priority: 0.2
	},
	'/privacy': {
		title: `개인정보 처리방침 | ${SITE_NAME}`,
		description: 'Suriefing 이 수집하는 개인정보와 보관·삭제 방법.',
		changefreq: 'yearly',
		priority: 0.2
	}
};

/**
 * @param {string} path
 * @returns {string}
 */
export const descriptionOf = (path) => PAGES[path]?.description ?? DEFAULT_DESCRIPTION;
