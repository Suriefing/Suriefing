"""수원대 본교 홈페이지 공지: 통합공지, 장학/대출, 취업, 대학원."""
from suriefing.crawler.sources.cms_board import CmsBoardSource
from suriefing.shared.config import settings


class _SuwonNotice(CmsBoardSource):
    @property
    def base_url(self) -> str:  # type: ignore[override]
        return settings.suwon_base_url.rstrip('/')


class MainNotice(_SuwonNotice):
    key, menuno = 'notice_main', 674


class ScholarshipNotice(_SuwonNotice):
    key, menuno = 'notice_scholarship', 2041


class JobNotice(_SuwonNotice):
    key, menuno = 'notice_job', 677


class GradNotice(_SuwonNotice):
    key, menuno = 'notice_grad', 675
