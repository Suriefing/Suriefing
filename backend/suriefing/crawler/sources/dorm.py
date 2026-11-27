"""기숙사(생활관) 공지. 본교와 같은 CMS, 표(table) 스킨."""
from suriefing.crawler.sources.cms_board import CmsBoardSource
from suriefing.shared.config import settings


class DormNotice(CmsBoardSource):
    key, menuno = 'dorm', 2158

    @property
    def base_url(self) -> str:  # type: ignore[override]
        return settings.dorm_base_url.rstrip('/')
