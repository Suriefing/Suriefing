import type { IconName } from './Icon.svelte';
import type { MessageKey } from '#lib/i18n/index.svelte.ts';

export interface NavItem {
	href: '/' | '/meal' | '/schedule' | '/map' | '/my';
	label: MessageKey;
	icon: IconName;
}

export const NAV_ITEMS: NavItem[] = [
	{ href: '/', label: 'nav.home', icon: 'home' },
	{ href: '/meal', label: 'nav.meal', icon: 'meal' },
	{ href: '/schedule', label: 'nav.schedule', icon: 'calendar' },
	{ href: '/map', label: 'nav.map', icon: 'map' },
	{ href: '/my', label: 'nav.my', icon: 'user' }
];

export function isActive(href: NavItem['href'], pathname: string): boolean {
	if (href === '/') return pathname === '/' || pathname.startsWith('/notices');
	return pathname === href || pathname.startsWith(href + '/');
}
