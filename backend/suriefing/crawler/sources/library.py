"""중앙도서관 공지. 도서관 사이트는 SPA(Pyxis)이며 JSON API를 직접 호출한다."""
from datetime import datetime

from suriefing.crawler.base import PostSource, RawPost
from suriefing.crawler.text import html_to_text
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.time_utils import KST

logger = getLogger(__name__)

BOARD_ID = 1  # 공지사항 게시판 번호


class LibraryNotice(PostSource):
    key = 'library'

    @property
    def _api(self) -> str:
        return f'{settings.library_base_url.rstrip("/")}/pyxis-api/1'

    def list_posts(self) -> list[RawPost]:
        data = self.fetcher.get_json(f'{self._api}/bulletin-boards/{BOARD_ID}/bulletins',
                                     params={'offset': 0, 'max': settings.crawler_max_posts_per_source})
        posts = [RawPost(
            external_id=str(b['id']), title=b['title'].strip(),
            url=f'{settings.library_base_url.rstrip("/")}/#/bulletin/{BOARD_ID}/{b["id"]}',
            posted_at=datetime.strptime(b['dateCreated'], '%Y-%m-%d %H:%M:%S').replace(tzinfo=KST),
            author=b.get('writer'), has_attachment=bool(b.get('attachmentCnt')),
        ) for b in data['data']['list']]
        logger.info('[%s] 목록 %d건 수집', self.key, len(posts))
        return posts

    def fetch_body(self, post: RawPost) -> str:
        data = self.fetcher.get_json(f'{self._api}/bulletins/{post.external_id}')
        return html_to_text(data['data'].get('content') or '')
