"""공지가 '나에게 해당하는지' 판단하고 개인화 점수를 계산한다."""
from datetime import date

from suriefing.shared.enums import IMPORTANCE_WEIGHT, AlertKind, Category, Importance
from suriefing.shared.models import Post, UserProfile
from suriefing.shared.time_utils import d_day, utc_to_kst_date


def target_matches(profile: UserProfile | None, target: dict | None) -> bool:
    """대상 제한이 있는 공지가 내 프로필과 맞는지. 프로필 값이 비어 있으면(모름) 맞다고 본다."""
    if not target or profile is None:
        return True
    if target.get('affiliations') and profile.affiliation not in target['affiliations']:
        return False
    if target.get('statuses') and profile.enrollment_status not in target['statuses']:
        return False
    if target.get('grades') and profile.grade is not None and profile.grade not in target['grades']:
        return False
    majors = target.get('majors')
    if majors and profile.major and not any(m in profile.major or profile.major in m for m in majors):
        return False
    if target.get('dorm_only') and not profile.dorm_resident:
        return False
    if target.get('international_only') and not profile.international_student:
        return False
    if target.get('shuttle_only') and not profile.shuttle_user:
        return False
    return True


_TARGET_KEYS = ('affiliations', 'statuses', 'grades', 'majors', 'dorm_only', 'international_only', 'shuttle_only')


def has_target(target: dict | None) -> bool:
    """대상 제한이 하나라도 있는 공지인가. 없으면 '전체' 대상 공지다."""
    return bool(target) and any(target.get(k) for k in _TARGET_KEYS)


FACILITY_ALERT_KINDS = (AlertKind.POWER, AlertKind.WATER, AlertKind.NETWORK, AlertKind.CONSTRUCTION)   # 정전·단수·인터넷·공사


def is_facility_post(post: Post) -> bool:
    """건물/시설물 공지인가: 카테고리가 시설·안전이거나, 활동에 정전·단수·인터넷·공사 소식이 붙어 있다."""
    return post.category == Category.FACILITY or any(a.alert_kind in FACILITY_ALERT_KINDS for a in post.activities)


def is_for_me(profile: UserProfile | None, target: dict | None, facility: bool = False) -> bool:
    """'맞춤' 공지인가: 대상이 정해져 있고 내가 그 대상에 해당한다. 전체 대상 공지는 맞춤이 아니다.
    facility=True(건물/시설물 공지)면 대상이 전체여도 맞춤으로 쳐서, 맞춤 필터·읽지 않은 맞춤 수·푸시 알림에 포함한다.
    '맞춤' 배지(matches_me)에는 이 예외를 쓰지 않는다."""
    return (facility or has_target(target)) and target_matches(profile, target)


def audience_matches(target: dict | None, affiliation: str, grade: int | None = None) -> bool:
    """공지 목록의 '대상자' 필터: 이 공지가 해당 대상(교직원 staff / 대학원생 grad / 재학생 undergrad + 학년)에게 해당하는가.
    대상 제한이 없는 항목은 모두에게 해당한다. 학년이나 학적(재학)을 제한한 공지는 소속이 비어 있어도 학부 재학생 대상으로 본다.
    기숙사·유학생·셔틀 같은 부가 조건은 보지 않는다."""
    if not target:
        return True
    affiliations = target.get('affiliations') or []
    undergrad_only = bool(target.get('grades') or target.get('statuses'))
    if affiliations and affiliation not in affiliations:
        return False
    if not affiliations and undergrad_only and affiliation != 'undergrad':
        return False
    if affiliation == 'undergrad':
        if target.get('statuses') and 'enrolled' not in target['statuses']:        # 재학생 필터: 휴학생·졸업생 전용 공지는 제외
            return False
        if grade is not None and target.get('grades') and grade not in target['grades']:
            return False
    return True


def audiences_match(target: dict | None, affiliations: list[str], grades: list[int] | None = None) -> bool:
    """대상자를 여러 개 고른 필터: 고른 대상 중 하나라도 해당하면 통과(합집합).
    재학생(undergrad)은 grades 를 주면 그 학년들 중 하나, 없으면 모든 학년이다. grades 만 주면 재학생을 고른 것으로 본다."""
    wanted = list(dict.fromkeys(affiliations))
    if grades and 'undergrad' not in wanted:
        wanted.append('undergrad')
    for a in wanted:
        if a == 'undergrad' and grades:
            if any(audience_matches(target, a, g) for g in grades):
                return True
        elif audience_matches(target, a):
            return True
    return False


def _explicit_hits(profile: UserProfile, target: dict) -> int:
    """대상이 명시되어 있고 내가 정확히 해당하는 조건 수(가산점용)."""
    hits = 0
    hits += bool(target.get('grades')) and profile.grade in target['grades']
    hits += bool(target.get('majors')) and bool(profile.major) and any(m in profile.major or profile.major in m for m in target['majors'])
    hits += bool(target.get('dorm_only')) and profile.dorm_resident
    hits += bool(target.get('international_only')) and profile.international_student
    hits += bool(target.get('shuttle_only')) and profile.shuttle_user
    return hits


def score(post: Post, profile: UserProfile | None, today: date) -> float:
    """중요도순 정렬 점수. 중요도 > 마감 임박 > 내 프로필 일치 순으로 영향이 크다."""
    s = IMPORTANCE_WEIGHT.get(Importance(post.importance), 1) * 10.0
    s -= min((today - utc_to_kst_date(post.posted_at)).days, 90) * 0.4   # 오래된 글일수록 감점(긴급 공지도 시간이 지나면 가라앉는다)
    dd = d_day(post.deadline, today)
    if dd is not None and dd >= 0:
        s += 6 if dd <= 3 else 3 if dd <= 7 else 0
    elif dd is not None:
        s -= 15                                                          # 마감이 지난 공지
    if profile is not None:
        if profile.dorm_resident and post.channel.key == 'dorm':
            s += 6
        target = post.target or {}
        if target_matches(profile, target):
            s += 4 * _explicit_hits(profile, target)
        else:
            s -= 25
    return s
