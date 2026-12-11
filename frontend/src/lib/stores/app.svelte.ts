import type { Theme } from '#lib/types.ts';
import { load, save } from '#lib/utils/storage.ts';

export type { Theme } from '#lib/types.ts';

interface BeforeInstallPromptEvent extends Event {
	prompt(): Promise<void>;
	userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

/** 화면 테마 · PWA 설치 상태 */
class AppState {
	theme = $state<Theme>('system');
	installEvent = $state<BeforeInstallPromptEvent | null>(null);
	standalone = $state(false);

	init() {
		this.theme = load<Theme>('theme', 'system');
		this.syncThemeColor();
		matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () =>
			this.syncThemeColor()
		);
		this.standalone =
			matchMedia('(display-mode: standalone)').matches ||
			(navigator as Navigator & { standalone?: boolean }).standalone === true;

		window.addEventListener('beforeinstallprompt', (e) => {
			e.preventDefault();
			this.installEvent = e as BeforeInstallPromptEvent;
		});
		window.addEventListener('appinstalled', () => {
			this.installEvent = null;
			this.standalone = true;
		});
	}

	setTheme(theme: Theme) {
		this.theme = theme;
		save('theme', theme);
		const root = document.documentElement;
		if (theme === 'system') delete root.dataset.theme;
		else root.dataset.theme = theme;
		this.syncThemeColor();
	}

	/**
	 * 브라우저·PWA 의 상태 표시줄·시스템 내비게이션 바 색(theme-color)을 지금 화면 바탕색과 맞춘다.
	 * app.html 의 theme-color 는 시스템 설정 기준이라, 마이에서 테마를 직접 고르면 여기서 덮어쓴다
	 */
	syncThemeColor() {
		const canvas = getComputedStyle(document.documentElement).getPropertyValue('--canvas').trim();
		if (!canvas) return;
		for (const meta of document.querySelectorAll<HTMLMetaElement>('meta[name="theme-color"]'))
			meta.content = canvas;
	}

	get canInstall() {
		return this.installEvent !== null && !this.standalone;
	}

	/** iOS 사파리는 설치 프롬프트가 없어 안내 문구로 대체한다 */
	get isIOS() {
		return /iphone|ipad|ipod/i.test(navigator.userAgent);
	}

	async install() {
		if (!this.installEvent) return;
		await this.installEvent.prompt();
		await this.installEvent.userChoice;
		this.installEvent = null;
	}
}

export const app = new AppState();
