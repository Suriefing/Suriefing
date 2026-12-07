/*
 * 다국어 (한국어 / 영어)
 * - 화면 문구만 번역한다. 공지 제목·요약·학식 메뉴 같은 데이터는 백엔드가 주는 그대로.
 * - 언어는 기기에 저장(localStorage)하고, 로그인 사용자는 프로필(language)에도 저장한다.
 *   저장값이 없으면 브라우저 언어로 정한다.
 */
import { load, save } from '#lib/utils/storage.ts';
import en from './en.ts';
import ko, { type MessageKey } from './ko.ts';
import type { Language } from '#lib/types.ts';

export type { MessageKey };

const DICTS: Record<Language, Record<MessageKey, string>> = { ko, en };

export const LANGUAGES: { value: Language; label: string }[] = [
	{ value: 'ko', label: '한국어' },
	{ value: 'en', label: 'English' }
];

class I18n {
	lang = $state<Language>('ko');

	/** 앱 시작 시 1회 */
	init() {
		const stored = load<Language | null>('lang', null);
		this.apply(stored ?? (navigator.language.toLowerCase().startsWith('ko') ? 'ko' : 'en'));
	}

	/** 기기에 저장된 선택이 없을 때만 서버에 저장된 언어를 따른다 */
	adoptServer(lang: Language | undefined) {
		if (lang && load<Language | null>('lang', null) === null) this.apply(lang);
	}

	set(lang: Language) {
		save('lang', lang);
		this.apply(lang);
	}

	private apply(lang: Language) {
		this.lang = lang;
		document.documentElement.lang = lang;
	}

	/** 사전에 없는 키(백엔드가 주는 채널 등)는 fallback 을 그대로 쓴다 */
	tr(key: string, fallback: string): string {
		return DICTS[this.lang][key as MessageKey] ?? fallback;
	}

	t(key: MessageKey, params?: Record<string, string | number>): string {
		let s = DICTS[this.lang][key] ?? ko[key];
		if (params) for (const [k, v] of Object.entries(params)) s = s.replaceAll(`{${k}}`, String(v));
		return s;
	}
}

export const i18n = new I18n();

/** 템플릿에서 쓰는 번역 함수 — i18n.lang 이 바뀌면 다시 그려진다 */
export const t = (key: MessageKey, params?: Record<string, string | number>) => i18n.t(key, params);

/** 백엔드 채널 이름 — 사전에 있으면 현재 언어로, 없으면 백엔드가 준 이름 */
export const channelName = (c: { key: string; name: string }) =>
	i18n.tr(`channelKey.${c.key}`, c.name);
