/*
 * 캠퍼스맵 '건물 소식' — 정전·단수·인터넷·공사·축제/행사·개방.
 * 백엔드가 공지 분석(AI)의 활동 세부 일정에서 만든다 (2026-12-14~):
 *   - 건물별: GET /buildings 의 alerts (진행 중이거나 30일 안에 시작, 날짜순)
 *   - 캠퍼스 전체(건물 없음): GET /campus/alerts
 * 여기는 화면에 쓰는 도우미만 둔다.
 */
import type { AlertKind, CampusAlert } from '#lib/types.ts';
import { formatDayShort } from '#lib/utils/date.ts';

export type { AlertKind, CampusAlert };

/** 급한 순서 (시설 소식 → 개방 → 행사) */
const ORDER: AlertKind[] = ['power', 'water', 'network', 'construction', 'open', 'event'];

/**
 * 종류별 칩 색 (Tailwind 가 찾을 수 있게 클래스 이름을 그대로 적는다). 색은 layout.css 의 --alert-* 토큰.
 * 정전 앰버 · 단수 파랑 · 인터넷 보라 · 공사 주황 · 행사 초록 · 개방 하늘(브랜드)
 */
const TONES: Record<AlertKind, string> = {
	power: 'bg-alert-power-bg text-alert-power-fg',
	water: 'bg-alert-water-bg text-alert-water-fg',
	network: 'bg-alert-network-bg text-alert-network-fg',
	construction: 'bg-alert-construction-bg text-alert-construction-fg',
	event: 'bg-alert-event-bg text-alert-event-fg',
	open: 'bg-alert-open-bg text-alert-open-fg'
};
export const alertTone = (kind: AlertKind) => TONES[kind];

/** 지금 진행 중인 소식의 종류 (중복 없이, 급한 순) — 지도 마커·건물 목록에 붙인다 */
export function currentKinds(alerts: CampusAlert[] | undefined): AlertKind[] {
	const kinds = new Set((alerts ?? []).filter((a) => a.active).map((a) => a.kind));
	return ORDER.filter((k) => kinds.has(k));
}

/**
 * 12.16 09:00–18:00 / 12.16 – 12.18 / 12.16 09:00 – 12.17 18:00
 * 종료일이 없으면(미정) 12.16 ~ (끝나는 날이 정해지지 않은 진행 중 소식)
 */
export function alertWhen(a: CampusAlert): string {
	const start = [formatDayShort(a.startDate), a.startTime].filter(Boolean).join(' ');
	if (!a.endDate) return a.endTime ? `${start}–${a.endTime}` : `${start} ~`;
	if (a.endDate === a.startDate) return a.endTime ? `${start}–${a.endTime}` : start;
	const end = [formatDayShort(a.endDate), a.endTime].filter(Boolean).join(' ');
	return `${start} – ${end}`;
}
