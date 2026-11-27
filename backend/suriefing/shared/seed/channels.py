"""공지 채널 기본값. 크롤러 소스 키(crawler/sources)와 key가 같아야 한다."""

CHANNELS = [
    # key, 표시명, 연결 기본 건물
    ('notice_main', '통합공지', None),
    ('notice_scholarship', '대출·장학', None),
    ('dorm', '기숙사', '기숙사'),
    ('notice_job', '취업지원', None),
    ('library', '중앙도서관', '중앙도서관'),
    ('notice_grad', '대학원', None),
    ('dsml', 'DS&ML센터', 'DS&ML센터'),
]
