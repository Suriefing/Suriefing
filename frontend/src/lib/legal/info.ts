/*
 * 약관·처리방침에 들어가는 운영자 정보와 시행일.
 * 수집 항목·외부 서비스가 바뀌면 privacy.ts 를 같이 고치고, 시행일(EFFECTIVE)과 개정 이력을 갱신한다.
 */
export const SERVICE_NAME = 'Suriefing';

/** 서비스를 만들고 운영하는 사람 (개인정보 보호책임자 겸임) */
export const OPERATORS = ['정민찬', '권은우', '윤지후'] as const;
export const OPERATORS_TEXT = OPERATORS.join(', ');

export const CONTACT_EMAIL = 'contact@suriefing.com';

/** 현재 약관·처리방침 시행일 (YYYY-MM-DD) */
export const EFFECTIVE = '2026-12-14';
