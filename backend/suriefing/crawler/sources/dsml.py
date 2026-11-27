"""DS&ML센터 공지. 본교와 같은 CMS."""
from suriefing.crawler.sources.cms_board import CmsBoardSource
from suriefing.shared.config import settings


class DsmlNotice(CmsBoardSource):
    key, menuno = 'dsml', 413

    @property
    def base_url(self) -> str:  # type: ignore[override]
        return settings.dsml_base_url.rstrip('/')
