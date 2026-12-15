"""사람이 직접 관리하는 데이터 모음. 공지 분석(AI)·크롤러가 알 수 없는 사정을 여기에 적는다.

코드는 건드리지 않고 이 파일의 목록만 고치면 된다. 고친 뒤 API 를 재시작(배포)하면 반영된다.
기간이 끝난 항목은 지워도 되고 그대로 둬도 된다(끝난 항목은 화면에 나오지 않는다).

1. MANUAL_ALERTS      캠퍼스맵 건물에 띄우는 소식(공사·정전·단수 등) — 공지에서 자동으로 못 뽑았거나 종료일이 없을 때
2. CAFETERIA_OVERRIDES 특정 기간의 학식 운영 변경(운영 안 함 / 운영 시간 변경) — 방학 중 운영 등
3. CAMPUS_ALERT_KINDS  캠퍼스 소식(GET /campus/alerts)에 보여 줄 소식 종류. 여기 없는 종류는 캠퍼스 소식에서 빠진다(건물을 눌렀을 때의 건물별 소식에는 계속 나온다)
"""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ManualAlert:
    kind: str                      # power|water|network|construction|event|open
    title: str                     # 화면에 보일 이름. post_id 가 있고 공지가 DB 에 있으면 공지 제목이 우선한다
    buildings: tuple[str, ...]     # 건물 이름(별칭 가능). 비우면 캠퍼스 전체 소식
    start_date: date
    end_date: date | None = None   # None = 종료일 미정(공사 중). 끝나면 날짜를 채우거나 항목을 지운다
    post_id: int | None = None     # 관련 공지(상세로 연결)
    location: str | None = None


@dataclass(frozen=True)
class CafeteriaOverride:
    cafeteria_key: str             # 'student' 학생식당 / 'staff' 교직원식당
    start_date: date
    end_date: date                 # 이 날까지 포함
    closed: bool = False           # True 면 이 기간 운영하지 않음(그날 식단을 숨기고 note 를 보여 준다)
    meal_type: str | None = None   # 'lunch' 등. None 이면 그 식당의 모든 끼니
    start_time: str | None = None  # 운영 시간 변경('HH:MM'). None 이면 그대로
    end_time: str | None = None
    note: str = ''                 # 화면에 보일 안내 문구


MANUAL_ALERTS: list[ManualAlert] = [
    # 공지 135: 사회관·혁신공과대학·제1공학관 환경개선공사 (진행 중, 종료일 미정)
    ManualAlert(kind='construction', title='환경개선공사', buildings=('사회관', '혁신공과대학', '제1공학관'),
                start_date=date(2026, 3, 12), post_id=135),
]

CAFETERIA_OVERRIDES: list[CafeteriaOverride] = [
    # 2026-12-14 ~ 2027-03-01 방학 중 운영: 학생식당은 쉬고, 한식뷔페(교직원식당)와 셀프라면만 11:00~13:30
    CafeteriaOverride('student', date(2026, 12, 14), date(2027, 3, 1), closed=True, note='방학 중에는 학생식당을 운영하지 않아요'),
    CafeteriaOverride('staff', date(2026, 12, 14), date(2027, 3, 1), meal_type='lunch', start_time='11:00', end_time='13:30',
                      note='방학 중에는 한식뷔페·셀프라면만 11:00~13:30에 운영해요'),
]

# 캠퍼스 소식 목록에 보여 줄 종류: power 정전 / water 단수 / event 행사. (construction 공사, open 개방, network 인터넷은 건물별 소식에만 나온다)
CAMPUS_ALERT_KINDS: tuple[str, ...] = ('event', 'water', 'power')
