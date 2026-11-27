"""크롤러 소스 등록부. 소스를 추가/교체하려면 여기에 키와 클래스를 등록하고 .env의 CRAWLER_SOURCES에 키를 넣는다."""
from suriefing.crawler.base import DataSource, PostSource
from suriefing.crawler.sources.academic_calendar import AcademicCalendar
from suriefing.crawler.sources.cafeteria import CafeteriaMenu
from suriefing.crawler.sources.dorm import DormNotice
from suriefing.crawler.sources.dsml import DsmlNotice
from suriefing.crawler.sources.library import LibraryNotice
from suriefing.crawler.sources.notice import GradNotice, JobNotice, MainNotice, ScholarshipNotice

REGISTRY: dict[str, type[PostSource] | type[DataSource]] = {
    cls.key: cls for cls in (MainNotice, ScholarshipNotice, JobNotice, GradNotice, DormNotice, LibraryNotice, DsmlNotice,
                             CafeteriaMenu, AcademicCalendar)
}
