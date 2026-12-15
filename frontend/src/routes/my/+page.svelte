<script lang="ts">
	import Seo from '#lib/components/Seo.svelte';
	import { beforeNavigate, goto } from '$app/navigation';
	import { asset, resolve } from '$app/paths';
	import { buildingName } from '#lib/campus.ts';
	import Avatar from '#lib/components/Avatar.svelte';
	import ConfirmDialog from '#lib/components/ConfirmDialog.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import KakaoButton from '#lib/components/KakaoButton.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Segmented from '#lib/components/Segmented.svelte';
	import Skeleton from '#lib/components/Skeleton.svelte';
	import Switch from '#lib/components/Switch.svelte';
	import UnsavedDialog from '#lib/components/UnsavedDialog.svelte';
	import WithdrawDialog from '#lib/components/WithdrawDialog.svelte';
	import { api } from '#lib/api/index.ts';
	import { LANGUAGES, i18n, t } from '#lib/i18n/index.svelte.ts';
	import { app } from '#lib/stores/app.svelte.ts';
	import { CONTACT_EMAIL } from '#lib/legal/info.ts';
	import { guide } from '#lib/stores/guide.svelte.ts';
	import { notify } from '#lib/stores/notify.svelte.ts';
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
		dormitory: false,
		shuttle: false
	};

	let form = $state<UserProfile>({ ...EMPTY });
	let saving = $state(false);
	let buildings = $state<Building[]>([]);

	/**
	 * 화면에 보이는 항목만 남긴 프로필 — 저장할 값이자 '변경 사항이 있는지' 비교 기준.
	 * 교직원은 전공(소속 부서)·학적·학년·기숙사를, 졸업생과 대학원생은 학년을 받지 않는다
	 */
	function normalize(p: UserProfile): UserProfile {
		const student = p.affiliation !== 'staff';
		const hasGrade = p.affiliation === 'undergrad' && p.status !== 'graduated';
		return {
			affiliation: p.affiliation,
			major: student ? p.major.trim() : '',
			status: student ? p.status : 'enrolled',
			grade: hasGrade ? p.grade : null,
			dormitory: student ? p.dormitory : false,
			// 교직원은 외국인 유학생 항목이 없다
			isInternational: student ? p.isInternational : false,
			shuttle: p.shuttle
		};
	}
	const savedProfile = $derived(normalize({ ...EMPTY, ...session.user?.profile }));
	/** 저장하지 않은 변경 사항이 있는지 */
	const dirty = $derived(
		!!session.user && JSON.stringify(normalize(form)) !== JSON.stringify(savedProfile)
	);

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

	$effect(() => {
		notify.refresh();
	});

	const isStudent = $derived(form.affiliation !== 'staff');
	const showGrade = $derived(form.affiliation === 'undergrad' && form.status !== 'graduated');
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

	/** 저장에 성공하면 true */
	async function save(e?: SubmitEvent): Promise<boolean> {
		e?.preventDefault();
		const profile = normalize(form);
		if (isStudent && !profile.major) {
			toast.show(t('my.majorRequired'));
			return false;
		}
		saving = true;
		try {
			await session.updateProfile(profile);
			// 서버가 실제로 저장한 값으로 다시 채운다 (서버가 모르는 항목은 저장 안 된 것이 화면에도 보이게)
			form = { ...form, ...normalize({ ...EMPTY, ...session.user?.profile }) };
			toast.show(t('my.saved'));
			return true;
		} catch {
			toast.show(t('my.saveFailed'));
			return false;
		} finally {
			saving = false;
		}
	}

	/* ── 저장하지 않고 나가려 할 때 ─────────────
	 * 앱 안에서 이동: 이동을 멈추고 확인 창을 띄운다
	 * 탭 닫기·새로고침·다른 사이트로 이동: 브라우저 기본 확인 창 (문구는 브라우저가 정한다)
	 */
	let unsavedOpen = $state(false);
	let pendingUrl: URL | null = null;
	let leaving = false;

	beforeNavigate((nav) => {
		if (!dirty || leaving) return;
		nav.cancel();
		if (nav.type === 'leave' || !nav.to) return;
		pendingUrl = nav.to.url;
		unsavedOpen = true;
	});

	async function leave(withSave: boolean) {
		if (withSave && !(await save())) {
			unsavedOpen = false;
			return;
		}
		unsavedOpen = false;
		leaving = true;
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- 사용자가 가려던 앱 안 주소
		if (pendingUrl) await goto(pendingUrl);
		leaving = false;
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

	async function toggleNotifications(want: boolean) {
		if (!session.authed) {
			toast.show(t('my.notifyNeedLogin'), { label: t('common.login'), href: resolve('/login') });
			return;
		}
		try {
			if (want) await notify.enable();
			else await notify.disable();
			toast.show(want ? t('my.notifyEnabled') : t('my.notifyOff'));
		} catch {
			toast.show(t('my.notifyFailed'));
		}
	}

	let withdrawOpen = $state(false);
	let withdrawing = $state(false);

	/**
	 * 회원 탈퇴: 카카오 재로그인 화면으로 이동한다. 본인 확인이 끝나면 서버가 카카오 연결을 끊고
	 * 계정·개인 데이터를 지운 뒤 /auth/callback?withdrawn=1 로 돌려보낸다 (마무리는 그 화면에서)
	 */
	async function withdraw() {
		withdrawing = true;
		leaving = true; // 작성 중인 내 정보가 있어도 '저장 안 함' 확인 없이 이동
		try {
			if (await session.withdraw()) {
				// 카카오 연결이 없는 계정(개발용)은 바로 삭제됐다
				filledFor = null;
				withdrawOpen = false;
				toast.show(t('my.withdrawn'));
				await goto(resolve('/'), { replace: true });
			}
		} catch {
			toast.show(t('my.withdrawFailed'));
			withdrawing = false;
			leaving = false;
		}
	}

	/** 로그아웃은 확인 창을 거친다 */
	let logoutOpen = $state(false);
	async function logout() {
		logoutOpen = false;
		await session.logout();
		filledFor = null;
		toast.show(t('my.loggedOut'));
	}

	const field =
		'h-11 w-full rounded-xl border border-line bg-surface px-3.5 text-[15px] transition-colors focus:border-fg-3 focus:outline-none';
	const labelCls = 'mb-1.5 block text-[13px] font-medium text-fg-2';
</script>

<Seo title={`${t('my.title')} | Suriefing`} />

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
					<Avatar user={session.user} class="size-14 bg-white/10 text-[20px] font-bold" />
					<div class="min-w-0 flex-1">
						<p class="text-[19px] font-bold">{session.user.nickname}</p>
						<!-- 요약 한 줄은 말줄임, 프로필이 없을 때의 안내 문구는 줄바꿈으로 끝까지 -->
						<p
							class="mt-0.5 text-[13.5px] text-white/65 {session.user.profile
								? 'truncate'
								: 'leading-snug break-keep'}"
						>
							{profileLine}
						</p>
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

						{#if isStudent}
							<div>
								<label for="major" class={labelCls}>{t('my.major')}</label>
								<input
									id="major"
									class={field}
									bind:value={form.major}
									placeholder={t('my.majorPlaceholder')}
									autocomplete="off"
								/>
							</div>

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

							{#if showGrade}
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

						<div class="divide-y divide-line overflow-hidden rounded-xl border border-line">
							<!-- 기숙사·외국인 유학생은 학생만, 셔틀버스는 교직원도 -->
							{#if isStudent}
								<Switch
									label={t('my.dorm')}
									hint={t('my.dormHint')}
									bind:checked={form.dormitory}
								/>
								<Switch
									label={t('my.international')}
									hint={t('my.internationalHint')}
									bind:checked={form.isInternational}
								/>
							{/if}
							<Switch
								label={t('my.shuttle')}
								hint={t('my.shuttleHint')}
								bind:checked={form.shuttle}
							/>
						</div>
					</div>

					<div class="border-t border-line px-5 py-4">
						<button
							type="submit"
							disabled={saving || !dirty}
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
					<Switch
						label={t('my.notify')}
						hint={notify.on
							? t('my.notifyOn')
							: notify.permission === 'denied'
								? t('my.notifyDenied')
								: notify.permission === 'unsupported'
									? app.isIOS && !app.standalone
										? t('my.notifyIOSInstall')
										: t('my.notifyUnsupported')
									: t('my.notifyDefault')}
						pad="px-5 py-4"
						bind:checked={() => notify.on, (v: boolean) => toggleNotifications(v)}
						disabled={notify.blocked || notify.busy}
					/>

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
					onclick={() => (logoutOpen = true)}
					class="flex w-full items-center justify-center gap-2 rounded-2xl border border-line bg-surface py-3.5 text-[14.5px] font-medium text-fg-2 hover:text-fg"
				>
					<Icon name="logout" size={18} />
					{t('my.logout')}
				</button>
				<button
					type="button"
					onclick={() => (withdrawOpen = true)}
					class="mx-auto block rounded-lg px-3 py-1.5 text-[13.5px] font-medium text-danger hover:bg-danger/10"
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

<ConfirmDialog
	open={logoutOpen}
	title={t('my.logoutTitle')}
	body={dirty ? [t('my.logoutBody'), t('my.logoutUnsaved')] : [t('my.logoutBody')]}
	confirmLabel={t('my.logout')}
	onconfirm={logout}
	onclose={() => (logoutOpen = false)}
/>

<UnsavedDialog
	open={unsavedOpen}
	{saving}
	onsave={() => leave(true)}
	ondiscard={() => leave(false)}
	onclose={() => (unsavedOpen = false)}
/>

<WithdrawDialog
	open={withdrawOpen}
	busy={withdrawing}
	onconfirm={withdraw}
	onclose={() => (withdrawOpen = false)}
/>
