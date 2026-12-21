"""수원대 CMS 게시판 공통 파서 (본교·기숙사·DS&ML센터가 같은 CMS를 쓴다).

목록은 `ul.board_basic_list > li` 또는 `table tbody tr` 두 가지 스킨이 있고,
글 링크는 onclick="submitForm(this,'view',글번호)" 형태다. 상세는 GET으로 조회된다.
"""
import re
from datetime import date, datetime

from bs4 import BeautifulSoup, Tag

from suriefing.crawler.base import PostSource, RawPost
from suriefing.crawler.images import extract_image_urls
from suriefing.crawler.text import html_to_text
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger
from suriefing.shared.time_utils import KST, today_kst

logger = getLogger(__name__)

_VIEW_RE = re.compile(r"submitForm\(this,\s*'view',\s*(\d+)\)")
_DATE_RE = re.compile(r'(\d{4})[-.](\d{2})[-.](\d{2})')
_BODY_SELECTORS = ['.board_viewcont', 'td.content', '.board_view .cont', '.view_cont']  # 목록형/표형 스킨 순


class CmsBoardSource(PostSource):
    base_url: str   # 예: https://www.suwon.ac.kr
    menuno: int     # index.html?menuno=N 의 N

    @property
    def list_url(self) -> str:
        return f'{self.base_url}/index.html?menuno={self.menuno}'

    _form: dict[str, str] | None = None   # 목록 폼의 hidden 값(ztag, siteno, boardno, page). 페이지 이동에 쓴다

    def list_posts(self) -> list[RawPost]:
        soup = BeautifulSoup(self.fetcher.get_text(self.list_url), 'html.parser')
        posts = self._parse_list(soup)[:settings.crawler_max_posts_per_source]
        logger.info('[%s] 목록 %d건 수집 (%s)', self.key, len(posts), self.list_url)
        return posts

    def list_page(self, page: int) -> list[RawPost]:
        """page(1부터)쪽 목록. 사이트의 쪽 이동(submitForm 'list')과 같이 act=list, pageIndex 를 POST 한다.
        고정 공지는 모든 쪽에 반복해서 나온다(is_pinned=True)."""
        if page == 1 or self._form is None:
            soup = BeautifulSoup(self.fetcher.get_text(self.list_url), 'html.parser')
            self._form = {i.get('name'): i.get('value', '') for i in soup.select('form[name=board] input[type=hidden]')}
            if page == 1:
                return self._parse_list(soup)
        data = {**self._form, 'act': 'list', 'pageIndex': str(page)}
        return self._parse_list(BeautifulSoup(self.fetcher.post_text(self.list_url, data=data), 'html.parser'))

    def _parse_list(self, soup: BeautifulSoup) -> list[RawPost]:
        hidden = {i.get('name'): i.get('value', '') for i in soup.select('input[type=hidden]')}
        board_no, site_no = hidden.get('boardno', ''), hidden.get('siteno', '')
        posts: list[RawPost] = []
        for a in soup.select('a[onclick*=submitForm]'):
            m = _VIEW_RE.search(a.get('onclick', ''))
            row = a.find_parent(['li', 'tr'])
            if not m or row is None:
                continue
            ext_id = m.group(1)
            title = (a.get('title') or a.get_text(' ', strip=True)).strip()
            url = f'{self.list_url}&bbsno={ext_id}&boardno={board_no}&siteno={site_no}&act=view'
            posts.append(RawPost(
                external_id=ext_id, title=title, url=url, posted_at=self._posted_at(row), author=self._author(row),
                is_pinned=bool(row.select_one('.notice')), has_attachment=bool(row.select_one('.icon_boardfile, .file img, .file span')),
            ))
        return posts

    def fetch_body(self, post: RawPost) -> str:
        soup = BeautifulSoup(self.fetcher.get_text(post.url), 'html.parser')
        for sel in _BODY_SELECTORS:
            node = soup.select_one(sel)
            if node:  # 이미지로만 된 공지는 빈 문자열(정상): 이미지가 있으면 이미지로, 없으면 제목만으로 분석한다
                post.image_urls = extract_image_urls(node, post.url)
                return html_to_text(node)
        raise ValueError(f'본문 영역을 찾지 못함 (사이트 구조 변경 가능성): {post.url}')

    @staticmethod
    def _posted_at(row: Tag) -> datetime:
        m = _DATE_RE.search(row.get_text(' '))
        if not m:
            return datetime.now(KST)
        d = date(int(m[1]), int(m[2]), int(m[3]))
        if d == today_kst():   # 날짜만 있는 사이트: 오늘 글은 '지금'으로 취급해 'n시간 전' 표시가 가능하게 한다
            return datetime.now(KST)
        return datetime(d.year, d.month, d.day, tzinfo=KST)

    @staticmethod
    def _author(row: Tag) -> str | None:
        w = row.select_one('.writer')
        if w:
            return w.get_text(strip=True) or None
        tds = row.find_all('td')
        return tds[2].get_text(strip=True) if len(tds) >= 4 else None
