/*
 * 목업 데이터 — 백엔드 연동 전 화면 확인용.
 * 날짜는 오늘 기준 상대값으로 만들어 언제 열어도 자연스럽게 보이게 한다.
 */
import type { Cafeteria, Meal, ScheduleEvent } from '#lib/types.ts';
import { addDays, parseISODate, startOfDay, toISODate } from '#lib/utils/date.ts';

const SOURCE = 'https://www.suwon.ac.kr';

function at(daysAgo: number, hour = 10): string {
	const d = addDays(startOfDay(), -daysAgo);
	d.setHours(hour);
	// 오늘 게시물이 아직 오지 않은 시각이면 조금 전으로 당긴다
	const now = Date.now();
	if (d.getTime() > now) d.setTime(now - (hour + 1) * 7 * 60_000);
	return d.toISOString();
}
const inDays = (n: number) => toISODate(addDays(startOfDay(), n));

/** 목업 공지 원본 (화면 모델 Notice 로는 mock/index.ts 에서 바꾼다) */
export interface NoticeFixture {
	id: string;
	channel: 'general' | 'scholarship' | 'dorm' | 'career' | 'library' | 'it';
	title: string;
	summary: string;
	points: string[];
	targets: string[];
	importance: 'high' | 'normal' | 'low';
	score: number;
	postedAt: string;
	deadline?: string;
	url: string;
	/** campus.ts 건물 id */
	buildingId?: string;
}

export function buildNotices(): NoticeFixture[] {
	return [
		{
			id: 'n1',
			channel: 'general',
			title: '2026학년도 동계 계절학기 수강신청 안내',
			summary: '포털에서 신청, 최대 6학점까지 수강 가능',
			points: [
				'신청 기간 동안 포털 > 수업 > 계절학기 메뉴에서 신청',
				'최대 6학점, 수강료는 학점당 납부',
				'폐강 기준 미달 과목은 신청 마감 후 공지'
			],
			targets: ['재학생'],
			importance: 'high',
			score: 92,
			postedAt: at(0, 9),
			deadline: inDays(5),
			url: SOURCE
		},
		{
			id: 'n2',
			channel: 'scholarship',
			title: '2027학년도 1학기 국가장학금 1차 신청 안내',
			summary: '한국장학재단 홈페이지에서 신청, 신입·재학생 모두 해당',
			points: [
				'한국장학재단 홈페이지 또는 앱에서 신청',
				'가구원 정보제공 동의까지 완료해야 접수 인정',
				'1차 미신청 시 2차 신청은 재학 중 제한 횟수 내에서만 가능'
			],
			targets: ['재학생', '신입생'],
			importance: 'high',
			score: 95,
			postedAt: at(1, 14),
			deadline: inDays(12),
			url: SOURCE
		},
		{
			id: 'n3',
			channel: 'dorm',
			title: '동계방학 기숙사 잔류 신청 안내',
			summary: '방학 중 거주 희망자는 기간 내 생활관 홈페이지에서 신청',
			points: [
				'잔류 기간: 종강 다음 날부터 개강 전날까지',
				'호실 재배정이 있을 수 있음',
				'미신청자는 종강 후 3일 이내 퇴사'
			],
			targets: ['기숙사생'],
			importance: 'high',
			score: 88,
			postedAt: at(2, 11),
			deadline: inDays(3),
			url: SOURCE,
			buildingId: 'dorm-a'
		},
		{
			id: 'n4',
			channel: 'library',
			title: '기말고사 기간 열람실 24시간 개방',
			summary: '시험 기간 2주 동안 제1·2열람실 24시간 운영',
			points: [
				'제1·2열람실 24시간 운영',
				'좌석 배정은 키오스크·앱으로만 가능',
				'야간에는 학생증 태그 후 출입'
			],
			targets: ['전체'],
			importance: 'normal',
			score: 70,
			postedAt: at(0, 13),
			deadline: inDays(21),
			url: SOURCE,
			buildingId: 'library'
		},
		{
			id: 'n5',
			channel: 'career',
			title: '하반기 채용연계형 현장실습 참여자 모집',
			summary: 'IT·제조 분야 12개 기업, 3·4학년 대상 모집',
			points: [
				'IT·제조 분야 12개 기업 참여',
				'현장실습 학점 인정 (최대 12학점)',
				'서류 및 기업 면접으로 선발'
			],
			targets: ['3·4학년'],
			importance: 'normal',
			score: 76,
			postedAt: at(3, 10),
			deadline: inDays(9),
			url: SOURCE
		},
		{
			id: 'n6',
			channel: 'it',
			title: '포털 시스템 정기 점검에 따른 서비스 중단 안내',
			summary: '점검 시간 동안 포털·LMS 접속 불가',
			points: [
				'점검 시간: 당일 0시 ~ 6시',
				'포털, LMS, 학사 시스템 모두 접속 불가',
				'점검 시간 이전에 과제 제출 권장'
			],
			targets: ['전체'],
			importance: 'normal',
			score: 64,
			postedAt: at(1, 17),
			deadline: inDays(4),
			url: SOURCE
		},
		{
			id: 'n7',
			channel: 'general',
			title: '2학기 강의평가 실시 안내',
			summary: '미참여 시 이번 학기 성적 조회가 제한됨',
			points: ['포털에서 수강 과목별로 참여', '미참여 시 성적 조회 제한', '응답 내용은 익명 처리'],
			targets: ['재학생'],
			importance: 'normal',
			score: 72,
			postedAt: at(4, 9),
			deadline: inDays(16),
			url: SOURCE
		},
		{
			id: 'n8',
			channel: 'scholarship',
			title: '학자금 대출 2차 신청 기간 안내',
			summary: '등록금·생활비 대출 모두 2차 기간에 신청 가능',
			points: ['등록금 대출과 생활비 대출 동시 신청 가능', '대출 실행 전 학적 상태 확인 필요'],
			targets: ['재학생'],
			importance: 'normal',
			score: 61,
			postedAt: at(5, 15),
			deadline: inDays(24),
			url: SOURCE
		},
		{
			id: 'n9',
			channel: 'career',
			title: '현직자와 함께하는 자기소개서 작성 특강',
			summary: '선착순 40명, 참석 시 비교과 포인트 지급',
			points: ['선착순 40명', '참석 시 비교과 포인트 지급', '개인 첨삭은 사전 제출자에 한함'],
			targets: ['전체'],
			importance: 'low',
			score: 48,
			postedAt: at(2, 16),
			deadline: inDays(6),
			url: SOURCE,
			buildingId: 'student-union'
		},
		{
			id: 'n10',
			channel: 'dorm',
			title: '생활관 정기 소방 점검 실시',
			summary: '점검 당일 오전 호실 출입이 있으니 귀중품 관리 필요',
			points: ['점검 당일 오전 중 호실 출입', '귀중품은 개인 보관'],
			targets: ['기숙사생'],
			importance: 'low',
			score: 52,
			postedAt: at(6, 10),
			deadline: inDays(2),
			url: SOURCE,
			buildingId: 'dorm-b'
		},
		{
			id: 'n11',
			channel: 'library',
			title: '전자자료 원격 접속 방식 변경 안내',
			summary: '교외 접속 시 포털 통합 로그인으로 변경',
			points: ['기존 프록시 방식 종료', '포털 계정으로 통합 로그인'],
			targets: ['전체'],
			importance: 'low',
			score: 40,
			postedAt: at(8, 11),
			url: SOURCE,
			buildingId: 'library'
		},
		{
			id: 'n12',
			channel: 'general',
			title: '2027학년도 1학기 휴·복학 신청 안내',
			summary: '휴학·복학 모두 포털에서 신청, 기간 외 신청 불가',
			points: ['포털 > 학적 > 휴·복학 신청', '군휴학은 입영통지서 제출 필요', '기간 외 신청 불가'],
			targets: ['재학생', '휴학생'],
			importance: 'normal',
			score: 66,
			postedAt: at(9, 10),
			deadline: inDays(40),
			url: SOURCE
		}
	];
}

export function buildAcademicEvents(): ScheduleEvent[] {
	return [
		{
			id: 'a1',
			title: '2학기 기말고사',
			date: inDays(21),
			endDate: inDays(27),
			kind: 'academic'
		},
		{ id: 'a2', title: '2학기 종강', date: inDays(28), kind: 'academic' },
		{
			id: 'a3',
			title: '성적 공시 기간',
			date: inDays(31),
			endDate: inDays(34),
			kind: 'academic'
		},
		{ id: 'a4', title: '동계 계절학기 개강', date: inDays(35), kind: 'academic' }
	];
}

/* ── 학식 ─────────────────────────────── */

const RICE = ['흑미밥', '잡곡밥', '쌀밥', '현미밥', '귀리밥'];
const SOUP = ['미역국', '된장찌개', '김치찌개', '어묵국', '소고기무국', '순두부찌개'];
const MAIN = [
	'제육볶음',
	'닭갈비',
	'돈까스',
	'고등어구이',
	'불고기',
	'치킨마요덮밥',
	'함박스테이크'
];
const SIDE = [
	'계란말이',
	'시금치나물',
	'감자조림',
	'콩나물무침',
	'깍두기',
	'배추김치',
	'잡채',
	'샐러드'
];
const BREAKFAST = ['토스트', '시리얼', '삶은 달걀', '요거트', '바나나', '주먹밥'];

function pick<T>(arr: T[], seed: number, n = 1): T[] {
	const out: T[] = [];
	for (let i = 0; i < n; i++) out.push(arr[(seed * 7 + i * 3) % arr.length]);
	return [...new Set(out)];
}

function meal(time: Meal['time'], s: number, price: number, hours: string): Meal {
	if (time === 'breakfast') return { time, corner: '', items: pick(BREAKFAST, s, 3), price, hours };
	return {
		time,
		corner: '',
		items: [...pick(RICE, s), ...pick(SOUP, s + 1), ...pick(MAIN, s + 2), ...pick(SIDE, s + 3, 3)],
		price,
		hours
	};
}

export function buildMeals(date: string): Cafeteria[] {
	const d = parseISODate(date);
	const s = d.getDate() + d.getMonth() * 31;
	const weekend = d.getDay() === 0 || d.getDay() === 6;
	return [
		{
			id: 'student',
			name: '학생식당',
			location: '학생회관',
			meals: weekend
				? []
				: [meal('lunch', s, 5500, '11:00–14:00'), meal('dinner', s + 5, 5500, '17:00–18:30')]
		},
		{
			id: 'staff',
			name: '교직원식당',
			location: '대학본부',
			meals: weekend ? [] : [meal('lunch', s + 2, 7000, '11:30–13:30')]
		}
	];
}
