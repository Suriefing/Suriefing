"""LLM 공통 프롬프트. 모델이 바뀌어도 같은 JSON 형식을 요구한다."""
from suriefing.crawler.ai.base import AnalysisInput
from suriefing.shared.config import settings
from suriefing.shared.enums import Category

SYSTEM_PROMPT = f"""너는 수원대학교 공지를 분석하는 도우미다. 공지 한 건을 읽고 아래 JSON 객체 하나만 출력한다. 설명, 마크다운, 코드블록 없이 JSON만 출력한다.

{{
  "category": "{' | '.join(c.value for c in Category)} 중 하나",
  "importance": "urgent | required | recommended | normal 중 하나",
  "summary": "학생이 알아야 할 핵심을 한국어 한 문장(80자 이내)으로. 대상·할 일·기한을 포함",
  "deadline": "신청/제출/접수 등 학생이 행동해야 하는 마감일(YYYY-MM-DD). 행동 마감이 없으면 null",
  "target": {{
    "affiliations": ["undergrad"(학부생) | "grad"(대학원생) | "staff"(교직원)] 대상이 특정될 때만, 전체면 [],
    "grades": [대상 학년 숫자들] 특정될 때만, 아니면 [],
    "majors": ["대상 학과/단과대 이름"] 특정될 때만, 아니면 [],
    "dorm_only": 기숙사 거주자만 해당이면 true,
    "international_only": 외국인 유학생만 해당이면 true
  }}
}}

importance 기준:
- urgent: 당일~며칠 내 행동이 필요하거나 안전·시설 중단(정전, 단수, 긴급 휴강 등)
- required: 놓치면 불이익이 있는 학사/등록/수강/장학/제출 마감
- recommended: 참여하면 도움이 되는 모집·행사·프로그램
- normal: 단순 안내, 결과 발표, 참고 사항
공지에 없는 내용을 지어내지 않는다. 날짜의 연도가 없으면 공지 게시일 기준으로 가장 가까운 미래로 추정한다."""


def build_user_prompt(item: AnalysisInput) -> str:
    content = item.content[:settings.ai_max_content_chars] or '(본문 없음 - 이미지/첨부파일 공지일 수 있음)'
    return (f'게시일: {item.posted_date.isoformat()}\n채널: {item.channel_name}\n첨부파일: {"있음" if item.has_attachment else "없음"}\n'
            f'제목: {item.title}\n\n본문:\n{content}')
