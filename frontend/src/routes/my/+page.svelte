<script lang="ts">
	import { goto } from '$app/navigation';
	import { asset, resolve } from '$app/paths';
	import { buildingName } from '#lib/campus.ts';
	import Icon from '#lib/components/Icon.svelte';
	import KakaoButton from '#lib/components/KakaoButton.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Segmented from '#lib/components/Segmented.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import Switch from '#lib/components/Switch.svelte';
	import WithdrawDialog from '#lib/components/WithdrawDialog.svelte';
	import { api } from '#lib/api/index.ts';
	import { LANGUAGES, i18n, t } from '#lib/i18n/index.svelte.ts';
	import { app } from '#lib/stores/app.svelte.ts';
	import { CONTACT_EMAIL } from '#lib/legal/info.ts';
	import { disablePush, enablePush, forgetDevicePush, hasPushSubscription } from '#lib/push.ts';
	import { guide } from '#lib/stores/guide.svelte.ts';
	import { session } from '#lib/stores/session.svelte.ts';
	import { toast } from '#lib/stores/toast.svelte.ts';
	import type {
		Affiliation,
		Building,
		EnrollmentStatus,
		Language,
		Theme,
		UserProfile
	} from '#lib/types.ts';

	const EMPTY: UserProfile = {
		affiliation: 'undergrad',
		isInternational: false,
		status: 'enrolled',
		grade: null,
		major: '',
		dormitory: false
	};

	let form = $state<UserProfile>({ ...EMPTY });
	let saving = $state(false);
	let buildings = $state<Building[]>([]);
	const readPermission = (): NotificationPermission | 'unsupported' =>
		'Notification' in window ? Notification.permission : 'unsupported';
	/** 브라우저 알림 권한 (스위치를 누른 뒤 다시 읽는다) */
	let notifyPermission = $derived(readPermission());

	// 로그인 사용자가 바뀔 때만 저장된 프로필로 폼을 채운다 (작성 중인 값 유지)
	let filledFor: string | null = null;
	$effect(() => {
		const user = session.user;
		if (user && filledFor !== user.id) {
			filledFor = user.id;
			form = { ...EMPTY, ...user.profile };
		}
	});

	// 팔로우한 건물 — 로그인 상태가 바뀌면 다시 받는다
	$effect(() => {
		if (session.status === 'loading') return;
		void session.user?.id;
		let stale = false;
		api
			.getBuildings()
			.then((b) => !stale && (buildings = b))
			.catch(() => {});
		return () => (stale = true);
	});

	/** 이 기기의 푸시 구독 여부 (확인 전엔 null) */
	let deviceSubscribed = $state<boolean | null>(null);
	$effect(() => {
		hasPushSubscription().then((v) => (deviceSubscribed = v));
	});

	/** 알림 스위치: 서버 설정이 켜져 있고, 브라우저 권한이 있고, 이 기기에 구독이 있어야 켜진 것 */
	let notifyOn = $derived(
		!!session.user?.settings.notifyEnabled &&
			notifyPermission === 'granted' &&
			deviceSubscribed === true
	);

	const isStudent = $derived(form.affiliation !== 'staff');
	const followedBuildings = $derived(buildings.filter((b) => b.followed));
	const profileLine = $derived.by(() => {
		const p = session.user?.profile;
		if (!p) return t('my.profileEmpty');
		return [
			p.major,
			p.affiliation === 'undergrad' && p.grade
				? t('my.grade', { n: p.grade })
				: t(`my.affiliation.${p.affiliation}`),
			p.affiliation !== 'staff' ? t(`my.status.${p.status}`) : null
		]
			.filter(Boolean)
			.join(' · ');
	});

	async function save(e: SubmitEvent) {
		e.preventDefault();
		if (!form.major.trim()) {
			toast.show(t('my.majorRequired'));
			return;
		}
		saving = true;
		try {
			await session.updateProfile({ ...form, major: form.major.trim() });
			toast.show(t('my.saved'));
		} catch {
			toast.show(t('my.saveFailed'));
		} finally {
			saving = false;
		}
	}

	/** 언어는 즉시 적용하고, 로그인 상태면 서버에도 저장한다 (알림 문구 언어에 쓰인다) */
	function changeLanguage(language: Language) {
		i18n.set(language);
		if (session.authed) session.updateSettings({ language }).catch(() => {});
	}

	function changeTheme(theme: Theme) {
		app.setTheme(theme);
		if (session.authed) session.updateSettings({ theme }).catch(() => {});
	}

	/** 스위치가 바뀐 뒤 호출된다. 실패하면 원래대로 돌린다 */
	async function toggleNotifications() {
		const want = notifyOn;
		if (!session.authed) {
			notifyOn = false;
			toast.show(t('my.notifyNeedLogin'), { label: t('common.login'), href: resolve('/login') });
			return;
		}
		try {
			if (want) await enablePush();
			else await disablePush();
			deviceSubscribed = want;
			toast.show(want ? t('my.notifyEnabled') : t('my.notifyOff'));
		} catch {
			notifyOn = !want;
			toast.show(t('my.notifyFailed'));
		} finally {
			notifyPermission = readPermission();
		}
	}

	let withdrawOpen = $state(false);
	let withdrawing = $state(false);

	/** 회원 탈퇴: 이 기기의 푸시 구독을 먼저 지우고, 서버의 계정·개인 데이터를 삭제한 뒤 홈으로 */
	async function withdraw() {
		withdrawing = true;
		try {
			await forgetDevicePush();
			await session.deleteAccount();
			filledFor = null;
			withdrawOpen = false;
			toast.show(t('my.withdrawn'));
			await goto(resolve('/'), { replace: true });
		} catch {
			toast.show(t('my.withdrawFailed'));
		} finally {
			withdrawing = false;
		}
	}

	async function logout() {
		await session.logout();
		filledFor = null;
		toast.show(t('my.loggedOut'));
	}

	const field =
		'h-11 w-full rounded-xl border border-line bg-surface px-3.5 text-[15px] transition-colors focus:border-fg-3 focus:outline-none';
	const labelCls = 'mb-1.5 block text-[13px] font-medium text-fg-2';
</script>

<svelte:head>
	<title>{t('my.title')} — Suriefing</title>
</svelte:head>

<div class="mx-auto w-full max-w-2xl md:px-8 xl:max-w-6xl">
	<PageHeader title={t('my.title')} />

	<div
		class="space-y-6 px-4 pb-12 md:px-0 xl:grid xl:grid-cols-[minmax(0,1fr)_380px] xl:gap-8 xl:space-y-0"
	>
		<div class="mt-4 space-y-6 md:mt-0">
			{#if session.status === 'loading'}
				<div class="rounded-2xl border border-line bg-surface p-6">
					<Skeleton class="h-5 w-32" />
					<Skeleton class="mt-3 h-4 w-56" />
				</div>
			{:else if session.status === 'guest'}
				<!-- 비로그인 -->
				<section class="rounded-3xl border border-line bg-surface p-6 md:p-8">
					<img src={asset('logo.svg')} alt="" width="44" height="44" class="size-11" />
					<h2 class="mt-5 text-[21px] leading-snug font-bold tracking-tight whitespace-pre-line">
						{t('my.guestTitle')}
					</h2>
					<p class="mt-2 text-[14.5px] text-fg-2">{t('my.guestBody')}</p>
					<KakaoButton class="mt-6 md:max-w-xs" />
				</section>
			{:else if session.user}
				<!-- 프로필 -->
				<section class="flex items-center gap-4 rounded-3xl bg-navy p-6 text-white">
					<span
						class="flex size-14 shrink-0 items-center justify-center rounded-full bg-white/10 text-[20px] font-bold"
					>
						{session.user.nickname.slice(0, 1)}
					</span>
					<div class="min-w-0">
						<p class="text-[19px] font-bold">{session.user.nickname}</p>
						<p class="mt-0.5 truncate text-[13.5px] text-white/65">{profileLine}</p>
					</div>
				</section>

				<!-- 학적 정보 -->
				<form onsubmit={save} class="rounded-2xl border border-line bg-surface" novalidate>
					<div class="border-b border-line px-5 py-4">
						<h2 class="text-[16px] font-bold">{t('my.info')}</h2>
						<p class="mt-0.5 text-[13px] text-fg-3">{t('my.infoHint')}</p>
					</div>

					<div class="space-y-5 px-5 py-5">
						<div>
							<span class={labelCls}>{t('my.affiliation')}</span>
							<Segmented
								label={t('my.affiliation')}
								size="md"
								bind:value={form.affiliation}
								options={(['undergrad', 'grad', 'staff'] as Affiliation[]).map((v) => ({
									value: v,
									label: t(`my.affiliation.${v}`)
								}))}
							/>
						</div>

						<div>
							<label for="major" class={labelCls}>
								{isStudent ? t('my.major') : t('my.department')}
							</label>
							<input
								id="major"
								class={field}
								bind:value={form.major}
								placeholder={isStudent ? t('my.majorPlaceholder') : t('my.departmentPlaceholder')}
								autocomplete="off"
							/>
						</div>

						{#if isStudent}
							<div>
								<span class={labelCls}>{t('my.status')}</span>
								<Segmented
									label={t('my.status')}
									size="md"
									bind:value={form.status}
									options={(['enrolled', 'leave', 'graduated'] as EnrollmentStatus[]).map((v) => ({
										value: v,
										label: t(`my.status.${v}`)
									}))}
								/>
							</div>

							{#if form.affiliation === 'undergrad'}
								<div class="sm:w-1/2">
									<label for="grade" class={labelCls}>{t('my.gradeLabel')}</label>
									<select id="grade" class={field} bind:value={form.grade}>
										<option value={null}>{t('my.select')}</option>
										{#each [1, 2, 3, 4, 5] as g (g)}
											<option value={g}
												>{g === 5 ? t('my.extraSemester') : t('my.grade', { n: g })}</option
											>
										{/each}
									</select>
								</div>
							{/if}
						{/if}

						<div class="divide-y divide-line rounded-xl border border-line">
							{#if isStudent}
								<div class="flex items-center justify-between gap-4 px-4 py-3.5">
									<div>
										<p class="text-[14.5px] font-medium">{t('my.dorm')}</p>
										<p class="text-[12.5px] text-fg-3">{t('my.dormHint')}</p>
									</div>
									<Switch label={t('my.dorm')} bind:checked={form.dormitory} />
								</div>
							{/if}
							<div class="flex items-center justify-between gap-4 px-4 py-3.5">
								<div>
									<p class="text-[14.5px] font-medium">{t('my.international')}</p>
									<p class="text-[12.5px] text-fg-3">{t('my.internationalHint')}</p>
								</div>
								<Switch label={t('my.international')} bind:checked={form.isInternational} />
							</div>
						</div>
					</div>

					<div class="border-t border-line px-5 py-4">
						<button
							type="submit"
							disabled={saving}
							class="h-11 w-full rounded-xl bg-brand text-[15px] font-semibold text-on-brand transition-colors hover:bg-brand-hover disabled:opacity-60 md:w-auto md:px-8"
						>
							{saving ? t('my.saving') : t('my.save')}
						</button>
					</div>
				</form>
			{/if}
		</div>

		<!-- 설정 -->
		<div class="space-y-6">
			{#if session.user}
				<section class="rounded-2xl border border-line bg-surface">
					<div class="flex items-center justify-between border-b border-line px-5 py-4">
						<h2 class="text-[16px] font-bold">{t('my.followedBuildings')}</h2>
						<a href={resolve('/map')} class="text-[13px] font-medium text-fg-3 hover:text-fg-2"
							>{t('nav.map')}</a
						>
					</div>
					{#if followedBuildings.length}
						<ul class="flex flex-wrap gap-2 px-5 py-4">
							{#each followedBuildings as b (b.id)}
								<li class="rounded-full bg-subtle px-3 py-1.5 text-[13.5px] font-medium">
									{buildingName(b, i18n.lang)}
								</li>
							{/each}
						</ul>
					{:else}
						<p class="px-5 py-4 text-[13.5px] text-fg-3">{t('my.followedEmpty')}</p>
					{/if}
				</section>
			{/if}

			<section class="rounded-2xl border border-line bg-surface">
				<h2 class="border-b border-line px-5 py-4 text-[16px] font-bold">{t('my.settings')}</h2>
				<div class="divide-y divide-line">
					<div class="flex items-center justify-between gap-4 px-5 py-4">
						<div>
							<p class="text-[14.5px] font-medium">{t('my.notify')}</p>
							<p class="text-[12.5px] text-fg-3">
								{#if notifyOn}{t('my.notifyOn')}
								{:else if notifyPermission === 'denied'}{t('my.notifyDenied')}
								{:else if notifyPermission === 'unsupported'}{t('my.notifyUnsupported')}
								{:else}{t('my.notifyDefault')}{/if}
							</p>
						</div>
						<Switch
							label={t('my.notify')}
							bind:checked={notifyOn}
							disabled={notifyPermission === 'denied' || notifyPermission === 'unsupported'}
							onchange={toggleNotifications}
						/>
					</div>

					<div class="flex items-center justify-between gap-4 px-5 py-4">
						<p class="text-[14.5px] font-medium">{t('my.theme')}</p>
						<Segmented
							label={t('my.theme')}
							bind:value={() => app.theme, (v: Theme) => changeTheme(v)}
							options={[
								{ value: 'system', label: t('my.theme.system') },
								{ value: 'light', label: t('my.theme.light') },
								{ value: 'dark', label: t('my.theme.dark') }
							]}
						/>
					</div>

					<div class="flex items-center justify-between gap-4 px-5 py-4">
						<p class="text-[14.5px] font-medium">{t('my.language')}</p>
						<Segmented
							label={t('my.language')}
							bind:value={() => i18n.lang, (v: Language) => changeLanguage(v)}
							options={LANGUAGES}
						/>
					</div>

					<button
						type="button"
						onclick={() => guide.show()}
						class="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-[14.5px] font-medium hover:bg-subtle/60"
					>
						{t('my.guide')}
						<Icon name="chevron-right" size={18} class="text-fg-3" />
					</button>

					{#if !app.standalone && (app.canInstall || app.isIOS)}
						<div class="flex items-center justify-between gap-4 px-5 py-4">
							<div>
								<p class="text-[14.5px] font-medium">{t('my.install')}</p>
								<p class="text-[12.5px] text-fg-3">
									{app.canInstall ? t('my.installHint') : t('my.installIOS')}
								</p>
							</div>
							{#if app.canInstall}
								<button
									type="button"
									onclick={() => app.install()}
									class="flex h-9 items-center gap-1.5 rounded-full border border-line-strong px-3.5 text-[13px] font-medium text-fg-2 hover:text-fg"
								>
									<Icon name="download" size={16} />
									{t('my.installButton')}
								</button>
							{/if}
						</div>
					{/if}
				</div>
			</section>

			{#if session.user}
				<button
					type="button"
					onclick={logout}
					class="flex w-full items-center justify-center gap-2 rounded-2xl border border-line bg-surface py-3.5 text-[14.5px] font-medium text-fg-2 hover:text-fg"
				>
					<Icon name="logout" size={18} />
					{t('my.logout')}
				</button>
				<button
					type="button"
					onclick={() => (withdrawOpen = true)}
					class="mx-auto block px-3 py-1 text-[13px] text-fg-3 underline underline-offset-2 hover:text-fg-2"
				>
					{t('my.withdraw')}
				</button>
			{/if}

			<!-- 서비스 정보: 약관·처리방침·문의 (로그인하지 않아도 보인다) -->
			<section class="rounded-2xl border border-line bg-surface">
				<h2 class="border-b border-line px-5 py-4 text-[16px] font-bold">{t('legal.section')}</h2>
				<ul class="divide-y divide-line">
					<li>
						<a
							href={resolve('/terms')}
							class="flex items-center justify-between gap-4 px-5 py-4 text-[14.5px] font-medium hover:bg-subtle/60"
						>
							{t('legal.terms')}
							<Icon name="chevron-right" size={18} class="text-fg-3" />
						</a>
					</li>
					<li>
						<a
							href={resolve('/privacy')}
							class="flex items-center justify-between gap-4 px-5 py-4 text-[14.5px] font-medium hover:bg-subtle/60"
						>
							{t('legal.privacy')}
							<Icon name="chevron-right" size={18} class="text-fg-3" />
						</a>
					</li>
					<li>
						<!-- eslint-disable svelte/no-navigation-without-resolve -- mailto 링크 -->
						<a
							href="mailto:{CONTACT_EMAIL}?subject={encodeURIComponent(t('legal.mailSubject'))}"
							class="flex items-center justify-between gap-4 px-5 py-4 text-[14.5px] font-medium hover:bg-subtle/60"
						>
							{t('legal.contact')}
							<span class="min-w-0 truncate text-[13px] font-normal text-fg-3">{CONTACT_EMAIL}</span
							>
						</a>
						<!-- eslint-enable svelte/no-navigation-without-resolve -->
					</li>
				</ul>
			</section>
		</div>
	</div>
</div>

<WithdrawDialog
	open={withdrawOpen}
	busy={withdrawing}
	onconfirm={withdraw}
	onclose={() => (withdrawOpen = false)}
/>
