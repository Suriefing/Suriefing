"""여러 계층이 공유하는 상수/열거형. DB에는 문자열로 저장한다."""
from enum import StrEnum


MAX_GRADE = 5   # 학년 1~4 + 5(초과학기)


class Importance(StrEnum):
    URGENT = 'urgent'            # 긴급
    REQUIRED = 'required'        # 필수
    RECOMMENDED = 'recommended'  # 권장
    NORMAL = 'normal'            # 일반


IMPORTANCE_WEIGHT = {Importance.URGENT: 4, Importance.REQUIRED: 3, Importance.RECOMMENDED: 2, Importance.NORMAL: 1}


class Category(StrEnum):
    ACADEMIC = '학사'
    SCHOLARSHIP = '장학·대출'
    JOB = '취업·진로'
    EVENT = '행사·공모전'
    FACILITY = '시설·안전'
    DORM = '기숙사'
    LIBRARY = '도서관'
    RESEARCH = '연구·대학원'
    ETC = '기타'


class AlertKind(StrEnum):
    """캠퍼스맵 '건물 소식'의 종류."""
    POWER = 'power'                # 정전
    WATER = 'water'                # 단수
    NETWORK = 'network'            # 인터넷·네트워크
    CONSTRUCTION = 'construction'  # 공사
    EVENT = 'event'                # 행사(특강·전시·공연·축제)
    OPEN = 'open'                  # 개방(시험기간 열람실 24시간 개방, 자료실 개방, 기숙사 통금 해제 등)


class Affiliation(StrEnum):
    UNDERGRAD = 'undergrad'  # 학부생
    GRAD = 'grad'            # 대학원생
    STAFF = 'staff'          # 교직원


class EnrollmentStatus(StrEnum):
    ENROLLED = 'enrolled'    # 재학
    LEAVE = 'leave'          # 휴학
    GRADUATED = 'graduated'  # 졸업


class Theme(StrEnum):
    SYSTEM = 'system'
    LIGHT = 'light'
    DARK = 'dark'


class Language(StrEnum):
    KO = 'ko'
    EN = 'en'


class MealType(StrEnum):
    BREAKFAST = 'breakfast'
    LUNCH = 'lunch'
    DINNER = 'dinner'


class PostSort(StrEnum):
    IMPORTANCE = 'importance'
    LATEST = 'latest'
    DEADLINE = 'deadline'
