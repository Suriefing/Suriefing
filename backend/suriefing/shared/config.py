"""모든 설정은 .env (또는 환경 변수)로 변경한다. 코드에 키/URL을 직접 쓰지 않는다."""
from functools import cached_property
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


def _split(value: str) -> list[str]:
    return [v.strip() for v in value.split(',') if v.strip()]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / '.env', env_file_encoding='utf-8', extra='ignore')

    # ── 공통 ──────────────────────────────
    app_name: str = 'Suriefing API'
    log_level: str = 'INFO'
    timezone: str = 'Asia/Seoul'
    database_url: str = f'sqlite:///{ROOT_DIR / "data" / "suriefing.db"}'

    # ── API 서버 ──────────────────────────
    root_path: str = ''                        # 리버스 프록시 하위 경로로 띄울 때 (예: /아이디/)
    client_url: str = 'http://localhost:5173'  # 프론트(PWA) 주소: 로그인 후 리다이렉트 대상
    cors_origins: str = 'http://localhost:5173'  # 쉼표로 구분
    internal_api_key: str = 'change-me'        # 크롤러 → API 데이터 입력용 키

    # ── 인증 ──────────────────────────────
    jwt_secret: str = 'change-me-too'
    jwt_algorithm: str = 'HS256'
    jwt_expire_minutes: int = 60 * 24 * 30
    dev_login_enabled: bool = False            # 카카오 키 없이 개발용 로그인(/auth/dev-login) 허용
    kakao_client_id: str = ''
    kakao_client_secret: str = ''
    kakao_redirect_uri: str = 'http://localhost:8000/auth/kakao/callback'

    # ── 웹 푸시(PWA) ───────────────────────
    vapid_public_key: str = ''
    vapid_private_key: str = ''
    vapid_subject: str = 'mailto:admin@example.com'
    push_min_importance: str = 'required'      # 이 중요도 이상은 모두에게(대상 해당 시) 알림 (urgent|required|recommended|normal)
    push_max_age_hours: int = 48               # 이보다 오래된 글은 알림 생략(최초 대량 수집 시 알림 폭탄 방지)
    reminder_days: str = '3,1,0'               # 담은 일정 D-n 알림 시점

    # ── 서비스 정책 ────────────────────────
    new_post_hours: int = 24                   # '새 공지' 기준
    deadline_soon_days: int = 7                # '이번 주 마감' 기준
    default_page_size: int = 20

    # ── 크롤러 ────────────────────────────
    api_base_url: str = 'http://localhost:8000'
    crawler_sources: str = 'notice_main,notice_scholarship,notice_job,notice_grad,dorm,library,dsml,cafeteria,academic_calendar'
    crawler_user_agent: str = 'SuriefingCrawler/0.1 (+University of Suwon AI Challenger)'
    crawler_timeout: float = 20.0
    crawler_request_delay: float = 0.5         # 요청 사이 대기(초): 학교 서버 부하 방지
    crawler_max_posts_per_source: int = 30
    suwon_base_url: str = 'https://www.suwon.ac.kr'
    dorm_base_url: str = 'https://swudorm.suwon.ac.kr'
    dsml_base_url: str = 'https://dsml.suwon.ac.kr'
    library_base_url: str = 'https://lib.suwon.ac.kr'

    # ── AI 분석 ───────────────────────────
    ai_provider: str = 'heuristic'             # local | claude | gemini | heuristic(LLM 없이 규칙 기반)
    ai_timeout: float = 120.0
    ai_max_content_chars: int = 6000
    local_llm_base_url: str = 'http://localhost:11434/v1'  # OpenAI 호환(Ollama, llama.cpp, vLLM ...)
    local_llm_model: str = 'qwen2.5:7b'
    local_llm_api_key: str = ''
    anthropic_api_key: str = ''
    anthropic_model: str = 'claude-haiku-5-5'
    gemini_api_key: str = ''
    gemini_model: str = 'gemini-2.5-flash'

    @cached_property
    def cors_origin_list(self) -> list[str]:
        return _split(self.cors_origins)

    @cached_property
    def crawler_source_list(self) -> list[str]:
        return _split(self.crawler_sources)

    @cached_property
    def reminder_day_list(self) -> list[int]:
        return [int(d) for d in _split(self.reminder_days)]


settings = Settings()
