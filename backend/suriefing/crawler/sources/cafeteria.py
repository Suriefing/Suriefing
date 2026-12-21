"""학식(금주의 식단). 본교 홈페이지 '대학생활 > 복지/문화 > 금주의 식단' (menuno=762)의 학생/교직원 식단표를 파싱한다."""
import re
from datetime import date, timedelta

from bs4 import BeautifulSoup, Tag

from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.base import DataSource
from suriefing.shared.config import settings
from suriefing.shared.enums import MealType
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import MealIn, MealsIn

logger = getLogger(__name__)

MENUNO = 762
MEAL_TYPES = {'조식': MealType.BREAKFAST, '중식': MealType.LUNCH, '석식': MealType.DINNER}
_RANGE_RE = re.compile(r'(\d{4})-(\d{2})-(\d{2})\(.\)\s*~')

# 사이트가 제공하지 않는 이용시간/가격은 여기서 관리한다 (식당 키 → 식사 → (시작, 종료, 가격)).
# 학교 공지로 바뀌면 이 표만 고치면 된다.
CAFETERIAS = {
    '학생': dict(key='student', name='학생식당', location='종합강의동', info={
        MealType.LUNCH: ('11:00', '14:00', 6500), MealType.DINNER: ('17:00', '18:30', 6500)}),
    '교직원': dict(key='staff', name='교직원식당', location='종합강의동', info={
        MealType.LUNCH: ('11:00', '14:00', 9000)}),
}


class CafeteriaMenu(DataSource):
    key = 'cafeteria'
    tables_found = 0   # 마지막 parse()에서 인식한 식단표 수 (0이면 사이트 구조가 바뀐 것)

    def run(self, api: ApiClient) -> int:
        html = self.fetcher.get_text(f'{settings.suwon_base_url.rstrip("/")}/index.html?menuno={MENUNO}')
        meals = self.parse(html)
        if not meals:
            if self.tables_found:   # 식단표는 있는데 칸이 비어 있음 = 다음 주 식단이 아직 안 올라온 것 (실패 아님)
                logger.info('[cafeteria] 식단표 %d개가 비어 있음: 아직 게시 전으로 보고 건너뜀', self.tables_found)
                return 0
            if '금주의 식단' in html:   # 식단 페이지는 열렸는데 표(또는 기간 문구)가 없음 = 식단이 아직 안 올라온 것으로 보고 건너뜀
                logger.info('[cafeteria] 식단 페이지에 식단표가 없음: 아직 게시 전으로 보고 건너뜀')
                return 0
            raise ValueError('식단 페이지가 아님 (사이트 구조 변경 또는 점검 가능성)')
        api.put_meals(MealsIn(meals=meals))
        return len(meals)

    def parse(self, html: str) -> list[MealIn]:
        soup = BeautifulSoup(html, 'html.parser')
        meals: list[MealIn] = []
        self.tables_found = 0
        for table in soup.select('table'):
            label = (table.get('summary') or (table.caption.get_text() if table.caption else '')).strip()
            cafe = next((c for k, c in CAFETERIAS.items() if k in label), None)
            rng = table.find_previous(string=_RANGE_RE)
            if cafe is None or rng is None or not table.select('thead th'):
                continue
            m = _RANGE_RE.search(rng)
            monday = date(int(m[1]), int(m[2]), int(m[3]))
            self.tables_found += 1
            meals += self._parse_table(table, cafe, monday)
        logger.info('[cafeteria] 식단 %d건 파싱', len(meals))
        return meals

    @staticmethod
    def _parse_table(table: Tag, cafe: dict, monday: date) -> list[MealIn]:
        n_days = len(table.select('thead th')) - 1   # '구분' 제외한 요일 수
        out: list[MealIn] = []
        meal_label = ''
        for tr in table.select('tbody tr'):
            cells = tr.find_all('td')
            if len(cells) < n_days:
                continue
            head, days = cells[:-n_days], cells[-n_days:]
            texts = [c.get_text(' ', strip=True) for c in head]
            if texts and texts[0] in MEAL_TYPES:
                meal_label, corner = texts[0], (texts[1] if len(texts) > 1 else '')
            else:  # 식사 칸이 rowspan으로 생략된 행: 앞 행의 식사를 이어받는다
                corner = texts[0] if texts else ''
            meal_type = MEAL_TYPES.get(meal_label)
            if meal_type is None:
                continue
            start, end, price = cafe['info'].get(meal_type, (None, None, None))
            for i, cell in enumerate(days):
                menu = [t.strip() for t in cell.get_text('\n').split('\n') if t.strip()]
                if menu:
                    out.append(MealIn(cafeteria_key=cafe['key'], cafeteria_name=cafe['name'], location=cafe['location'],
                                      date=monday + timedelta(days=i), meal_type=meal_type, corner=corner, menu=menu,
                                      start_time=start, end_time=end, price=price))
        return out
