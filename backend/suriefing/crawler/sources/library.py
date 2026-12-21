"""중앙도서관 공지. 도서관 사이트는 SPA(Pyxis)이며 JSON API를 직접 호출한다."""
from datetime import datetime

from suriefing.crawler.base import PostSource, RawPost
from suriefing.crawler.images import extract_image_urls
from suriefing.crawler.text import html_to_text
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.time_utils import KST

logger = getLogger(__name__)

BOARD_ID = 1  # 공지사항 게시판 번호
PAGE_SIZE = 50  # 과거 글 수집(list_page) 한 쪽의 건수


class LibraryNotice(PostSource):
    key = 'library'

    @property
    def _api(self) -> str:
        return f'{settings.library_base_url.rstrip("/")}/pyxis-api/1'

    def list_posts(self) -> list[RawPost]:
        posts = self._fetch_list(0, settings.crawler_max_posts_per_source)
        logger.info('[%s] 목록 %d건 수집', self.key, len(posts))
        return posts

    def list_page(self, page: int) -> list[RawPost]:
        return self._fetch_list((page - 1) * PAGE_SIZE, PAGE_SIZE)

    def _fetch_list(self, offset: int, size: int) -> list[RawPost]:
        data = self.fetcher.get_json(f'{self._api}/bulletin-boards/{BOARD_ID}/bulletins', params={'offset': offset, 'max': size})
        return [RawPost(
            external_id=str(b['id']), title=b['title'].strip(),
            url=f'{settings.library_base_url.rstrip("/")}/#/bulletin/{BOARD_ID}/{b["id"]}',
            posted_at=datetime.strptime(b['dateCreated'], '%Y-%m-%d %H:%M:%S').replace(tzinfo=KST),
            author=b.get('writer'), has_attachment=bool(b.get('attachmentCnt')),
        ) for b in data['data']['list']]

    def fetch_body(self, post: RawPost) -> str:
        data = self.fetcher.get_json(f'{self._api}/bulletins/{post.external_id}')
        content = data['data'].get('content') or ''
        post.image_urls = extract_image_urls(content, post.url)
        return html_to_text(content)
