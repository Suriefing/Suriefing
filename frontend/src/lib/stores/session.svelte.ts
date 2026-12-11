import { api } from '#lib/api/index.ts';
import { setUnauthorizedHandler } from '#lib/api/client.ts';
import type { User, UserProfile, UserSettings } from '#lib/types.ts';

type Status = 'loading' | 'authed' | 'guest';

class Session {
	user = $state<User | null>(null);
	status = $state<Status>('loading');

	get authed() {
		return this.status === 'authed';
	}

	/** 앱 시작·로그인 직후: 토큰으로 내 정보를 받아 로그인 상태를 정한다 */
	async load() {
		try {
			this.user = await api.getMe();
		} catch {
			// 서버가 꺼져 있는 등 — 일단 비로그인으로 보여준다 (토큰은 남겨 둔다)
			this.user = null;
		}
		this.status = this.user ? 'authed' : 'guest';
	}

	login() {
		api.login();
	}

	/** 개발용 로그인 (PUBLIC_DEV_LOGIN) */
	async devLogin(nickname = '수원이') {
		await api.devLogin(nickname);
		await this.load();
	}

	async logout() {
		await api.logout();
		this.expire();
	}

	/**
	 * 회원 탈퇴 시작 — 카카오 재로그인 화면으로 이동한다 (본인 확인 → 카카오 연결 끊기 → 삭제는 서버가,
	 * 마무리는 /auth/callback?withdrawn=1). 카카오 연결이 없는 계정은 바로 삭제되고 true 를 돌려준다
	 */
	async withdraw(): Promise<boolean> {
		const url = await api.startWithdraw();
		if (url) {
			window.location.href = url;
			return false;
		}
		this.expire();
		return true;
	}

	/** 토큰이 만료됐거나 로그아웃했을 때 */
	expire() {
		this.user = null;
		this.status = 'guest';
	}

	async updateProfile(profile: UserProfile) {
		this.user = await api.updateProfile(profile);
	}

	async updateSettings(settings: Partial<UserSettings>) {
		this.user = await api.updateSettings(settings);
	}
}

export const session = new Session();
setUnauthorizedHandler(() => session.expire());
