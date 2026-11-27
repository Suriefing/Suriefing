from datetime import date

from suriefing.crawler.ai.base import AnalysisInput
from suriefing.crawler.ai.heuristic import HeuristicAnalyzer, extract_deadline
from suriefing.crawler.ai.parsing import extract_json, to_analysis


def _item(title, content='', channel='notice_main'):
    return AnalysisInput(channel_key=channel, channel_name='통합공지', title=title, content=content, posted_date=date(2026, 11, 17))


def test_deadline_variants():
    posted = date(2026, 11, 17)
    assert extract_deadline('신청기간: 2026.11.20(금) ~ 2026.12.05(토)', posted) == date(2026, 12, 5)
    assert extract_deadline('12월 3일(목)까지 제출', posted) == date(2026, 12, 3)
    assert extract_deadline('12/3까지 신청', posted) == date(2026, 12, 3)
    assert extract_deadline('접수 마감 1월 5일', date(2026, 12, 20)) == date(2027, 1, 5)   # 연도 넘김
    assert extract_deadline('2026년 1월 5일 행사 안내', posted) is None                    # 과거 + 마감 단어 없음


def test_importance_and_category():
    a = HeuristicAnalyzer().analyze(_item('기숙사 건물 전체 정전 안내', channel='dorm'))
    assert a.importance.value == 'urgent' and a.category.value == '기숙사'
    b = HeuristicAnalyzer().analyze(_item('2027학년도 국가장학금 신청 안내', '신청기간 ~ 12월 3일'))
    assert b.importance.value == 'required' and b.deadline == date(2026, 12, 3)
    c = HeuristicAnalyzer().analyze(_item('공모전 참가자 모집'))
    assert c.importance.value == 'recommended'


def test_llm_json_is_validated():
    raw = extract_json('설명...\n```json\n{"category":"없는분류","importance":"urgent","summary":"요약","deadline":"2030-01-01",'
                       '"target":{"affiliations":["grad","x"],"grades":["3","9"],"dorm_only":1}}\n```')
    a = to_analysis(raw, _item('제목'), 'test')
    assert a.category.value == '기타'             # 잘못된 분류는 기타로
    assert a.deadline is None                      # 게시일에서 1년 넘게 먼 날짜는 버림
    assert a.target.affiliations == ['grad'] and a.target.grades == [3] and a.target.dorm_only
