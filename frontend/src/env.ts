import { defineEnvVars } from '@sveltejs/kit/env';

export const variables = defineEnvVars({
	PUBLIC_API_BASE_URL: {
		public: true,
		static: true,
		description: '백엔드 API 주소 (예: https://api.example.com). 끝에 / 없이.',
		schema: (value) => (value ?? '').replace(/\/$/, '')
	},
	PUBLIC_USE_MOCK: {
		public: true,
		static: true,
		description: 'true 면 백엔드 없이 목업 데이터로 동작한다.',
		schema: (value) => value !== 'false'
	}
});
