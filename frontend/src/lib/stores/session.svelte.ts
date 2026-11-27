import { api } from '#lib/api/index.ts';
import type { User, UserProfile } from '#lib/types.ts';

type Status = 'loading' | 'authed' | 'guest';

class Session {
	user = $state<User | null>(null);
	status = $state<Status>('loading');

	get authed() {
		return this.status === 'authed';
	}

	/** 앱 시작 시 1회: /api/me 로 로그인 상태 확인 */
	async load() {
		try {
			this.user = await api.getMe();
		} catch {
			this.user = null;
		}
		this.status = this.user ? 'authed' : 'guest';
	}

	login() {
		api.login();
	}

	async logout() {
		await api.logout();
		this.user = null;
		this.status = 'guest';
	}

	async updateProfile(profile: UserProfile) {
		this.user = await api.updateProfile(profile);
	}

	isFollowing(buildingId: string) {
		return this.user?.followedBuildings.includes(buildingId) ?? false;
	}

	/** 낙관적 업데이트 후 실패하면 되돌린다 */
	async toggleFollow(buildingId: string) {
		if (!this.user) return;
		const prev = this.user.followedBuildings;
		const follow = !prev.includes(buildingId);
		this.user.followedBuildings = follow
			? [...prev, buildingId]
			: prev.filter((id) => id !== buildingId);
		try {
			await api.setFollow(buildingId, follow);
		} catch (e) {
			this.user.followedBuildings = prev;
			throw e;
		}
	}
}

export const session = new Session();
