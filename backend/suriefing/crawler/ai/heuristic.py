"""규칙 기반 분석기: LLM 없이 키워드/정규식으로 분류·마감일·요약을 뽑는다. LLM 실패 시 대체용이자 기본값."""
import re
from datetime import date

from suriefing.crawler.ai.base import Analyzer, AnalysisInput
from suriefing.shared.enums import MAX_GRADE, Category, Importance
from suriefing.shared.schemas.ingest import Analysis, Target

URGENT = ('긴급', '정전', '단수', '화재', '소방', '휴강', '폐쇄', '임시 휴관', '당일', '오늘까지', '내일까지')
REQUIRED = ('필수', '반드시', '수강신청', '등록금', '납부', '제출', '신청 기간', '신청기간', '접수 마감', '마감', '장학', '졸업', '휴학', '복학')
RECOMMENDED = ('모집', '참가', '참여', '공모', '특강', '설명회', '프로그램', '행사', '채용', '인턴')

CATEGORY_KEYWORDS = [
    (Category.SCHOLARSHIP, ('장학', '학자금', '대출')),
    (Category.JOB, ('취업', '채용', '인턴', '진로', '일자리', '현장실습')),
    (Category.FACILITY, ('정전', '단수', '소방', '점검', '공사', '주차')),
    (Category.ACADEMIC, ('수강', '학점', '성적', '휴학', '복학', '졸업', '계절학기', '등록금', '시험', '학사')),
    (Category.EVENT, ('공모전', '특강', '행사', '축제', '설명회', '대회')),
]
CHANNEL_CATEGORY = {'dorm': Category.DORM, 'library': Category.LIBRARY, 'notice_scholarship': Category.SCHOLARSHIP,
                    'notice_job': Category.JOB, 'notice_grad': Category.RESEARCH}

_FULL = re.compile(r'(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})')
_MD = re.compile(r'(?<!\d)(\d{1,2})\s*(?:월\s*(\d{1,2})\s*일|/\s*(\d{1,2})(?!\d))')
_DEADLINE_LINE = re.compile(r'마감|까지|~|기한|접수|신청|제출')


def extract_deadline(text: str, posted: date) -> date | None:
    """마감 관련 단어가 있는 줄에서 가장 늦은 날짜(게시일 이후)를 마감으로 본다."""
    found: list[date] = []
    for line in text.split('\n'):
        if not _DEADLINE_LINE.search(line):
            continue
        for y, m, d in _FULL.findall(line):
            found.append(_safe_date(int(y), int(m), int(d)))
        for m, d1, d2 in _MD.findall(_FULL.sub('', line)):
            d = int(d1 or d2)
            cand = _safe_date(posted.year, int(m), d)
            if cand and cand < posted and (posted - cand).days > 60:  # 연말 공지의 다음 해 날짜
                cand = _safe_date(posted.year + 1, int(m), d)
            found.append(cand)
    valid = [d for d in found if d and 0 <= (d - posted).days <= 366]
    return max(valid) if valid else None


def _safe_date(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _summary(item: AnalysisInput) -> str:
    for line in item.content.split('\n'):
        line = line.strip()
        if len(line) >= 15 and line != item.title:
            return line[:80] + ('…' if len(line) > 80 else '')
    return item.title


class HeuristicAnalyzer(Analyzer):
    name = 'heuristic'

    def analyze(self, item: AnalysisInput) -> Analysis:
        text = f'{item.title}\n{item.content}'
        deadline = extract_deadline(text, item.posted_date)

        importance = Importance.NORMAL
        if any(k in item.title for k in URGENT):
            importance = Importance.URGENT
        elif any(k in item.title for k in REQUIRED) or (deadline and (deadline - item.posted_date).days <= 14 and any(k in text for k in REQUIRED)):
            importance = Importance.REQUIRED
        elif any(k in item.title for k in RECOMMENDED):
            importance = Importance.RECOMMENDED

        category = CHANNEL_CATEGORY.get(item.channel_key) or next(
            (c for c, kws in CATEGORY_KEYWORDS if any(k in item.title for k in kws)), Category.ETC)

        target = Target()
        if item.channel_key == 'notice_grad':
            target.affiliations = ['grad']
        grades = sorted({int(g) for g in re.findall(r'(\d)\s*학년', item.title)})
        target.grades = [g for g in grades if 1 <= g <= MAX_GRADE]
        target.international_only = '외국인 유학생' in item.title or '유학생' in item.title
        target.shuttle_only = '셔틀' in item.title
        return Analysis(category=category, importance=importance, summary=_summary(item), deadline=deadline, target=target, model=self.name)
