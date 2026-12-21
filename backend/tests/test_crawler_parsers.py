from suriefing.crawler.sources.academic_calendar import AcademicCalendar
from suriefing.crawler.sources.cafeteria import CafeteriaMenu
from suriefing.crawler.sources.cms_board import CmsBoardSource

CAFETERIA_HTML = """
<div class="r_btn_wrap"><p class="fl">2026-11-23(월) ~ 2026-11-27(금)</p></div>
<table summary="학생 식단표"><caption>학생 식단표</caption><thead><tr><th colspan="2">구분</th><th>월</th><th>화</th></tr></thead>
<tbody><tr><td>중식</td><td>Little Kitchen</td><td>장칼국수<br>군만두</td><td>치킨까스<br>밥</td></tr>
<tr><td>석식</td><td>Corner2</td><td>비빔밥</td><td></td></tr></tbody></table>
<div class="r_btn_wrap"><p class="fl">2026-11-23(월) ~ 2026-11-27(금)</p></div>
<table summary="교직원 식단표"><caption>교직원 식단표</caption><thead><tr><th>구분</th><th>월</th><th>화</th></tr></thead>
<tbody><tr><td>중식</td><td>제육</td><td>카레</td></tr></tbody></table>
"""


def test_cafeteria_parse():
    meals = CafeteriaMenu(None).parse(CAFETERIA_HTML)
    assert len(meals) == 5   # 학생 중식 2일 + 석식 1일(빈 칸 제외) + 교직원 중식 2일
    first = meals[0]
    assert (first.cafeteria_key, first.corner, first.menu, first.start_time, first.price) == ('student', 'Little Kitchen', ['장칼국수', '군만두'], '11:00', 6500)
    staff = [m for m in meals if m.cafeteria_key == 'staff']
    assert staff[1].date.isoformat() == '2026-11-24' and staff[1].corner == '' and staff[1].menu == ['카레']


class _FakeFetcher:
    def __init__(self, html):
        self.html = html

    def get_text(self, url):
        return self.html


class _FakeApi:
    def __init__(self):
        self.saved = None

    def put_meals(self, meals):
        self.saved = meals


def test_cafeteria_empty_table_is_not_failure():
    """식단표는 있는데 칸이 비어 있으면(다음 주 식단 미게시) 실패가 아니라 0건으로 끝난다."""
    empty = CAFETERIA_HTML.replace('장칼국수<br>군만두', '').replace('치킨까스<br>밥', '').replace('비빔밥', '') \
        .replace('제육', '').replace('카레', '')
    api = _FakeApi()
    assert CafeteriaMenu(_FakeFetcher(empty)).run(api) == 0
    assert api.saved is None   # 빈 식단으로 기존 데이터를 덮어쓰지 않는다


def test_cafeteria_no_table_is_failure():
    """식단 페이지가 아니면(점검·구조 변경)  실패로 남긴다."""
    import pytest
    with pytest.raises(ValueError):
        CafeteriaMenu(_FakeFetcher('<html><body>점검 중</body></html>')).run(_FakeApi())


def test_cafeteria_page_without_tables_is_skipped():
    """식단 페이지는 열렸는데 표가 아예 없으면(식단 미게시) 실패가 아니라 0건으로 건너뛴다."""
    api = _FakeApi()
    assert CafeteriaMenu(_FakeFetcher('<html><title>금주의 식단</title><body><div>등록된 식단이 없습니다</div></body></html>')).run(api) == 0
    assert api.saved is None


def test_academic_calendar_parse():
    html = '<table><tbody id="listArea"><tr><td>2026.12.22(월) ~ 2027.01.09(금)</td><td class="subject"><strong>동계 계절학기</strong></td></tr>' \
           '<tr><td>2026.02.12(목)</td><td class="subject"><strong>학위수여식</strong></td></tr></tbody></table>'
    ev = AcademicCalendar(None).parse(html)
    assert (ev[0].start_date.isoformat(), ev[0].end_date.isoformat()) == ('2026-12-22', '2027-01-09')
    assert ev[1].end_date is None


class _Board(CmsBoardSource):
    key, menuno, base_url = 'x', 1, 'https://example.com'


class _FakeFetcher:
    def __init__(self, html): self.html = html
    def get_text(self, url, **kw): return self.html


def test_cms_board_both_skins():
    li = """<input type="hidden" name="boardno" value="9"/><input type="hidden" name="siteno" value="3"/>
    <ul class="board_basic_list"><li><div class="num"><span class="notice">공지</span></div>
    <a onclick="return submitForm(this,'view',101);" title="제목A">제목A</a><span class="date">2026-11-20</span><span class="writer">학생처</span></li></ul>"""
    p = _Board(_FakeFetcher(li)).list_posts()[0]
    assert (p.external_id, p.title, p.author, p.is_pinned) == ('101', '제목A', '학생처', True)
    assert p.url.endswith('bbsno=101&boardno=9&siteno=3&act=view')
    tr = """<table><tbody><tr><td><div class="num">3</div></td><td class="subject"><a onclick="return submitForm(this,'view',7);" title="표형">표형</a></td>
    <td>기숙사</td><td>2026-11-26</td><td>18</td></tr></tbody></table>"""
    q = _Board(_FakeFetcher(tr)).list_posts()[0]
    assert (q.external_id, q.author, q.is_pinned) == ('7', '기숙사', False)
