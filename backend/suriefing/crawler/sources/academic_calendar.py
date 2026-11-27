"""학사일정. 본교 홈페이지 '학사/행정 > 대학 > 학사일정' (menuno=727)의 행사일정 표."""
import re
from datetime import date

from bs4 import BeautifulSoup

from suriefing.crawler.api_client import ApiClient
from suriefing.crawler.base import DataSource
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.schemas.ingest import AcademicEventIn, AcademicEventsIn

logger = getLogger(__name__)

MENUNO = 727
_DATE_RE = re.compile(r'(\d{4})\.(\d{2})\.(\d{2})')


class AcademicCalendar(DataSource):
    key = 'academic_calendar'

    def run(self, api: ApiClient) -> int:
        html = self.fetcher.get_text(f'{settings.suwon_base_url.rstrip("/")}/index.html?menuno={MENUNO}')
        events = self.parse(html)
        if not events:
            raise ValueError('학사일정을 한 건도 파싱하지 못함 (사이트 구조 변경 가능성)')
        api.put_academic_events(AcademicEventsIn(events=events))
        return len(events)

    def parse(self, html: str) -> list[AcademicEventIn]:
        soup = BeautifulSoup(html, 'html.parser')
        events = []
        for tr in soup.select('#listArea tr'):
            tds = tr.find_all('td')
            if len(tds) < 2:
                continue
            dates = [date(int(a), int(b), int(c)) for a, b, c in _DATE_RE.findall(tds[0].get_text())]
            title = tds[1].get_text(' ', strip=True)
            if dates and title:
                events.append(AcademicEventIn(title=title, start_date=dates[0], end_date=dates[1] if len(dates) > 1 else None))
        logger.info('[academic_calendar] 학사일정 %d건 파싱', len(events))
        return events
