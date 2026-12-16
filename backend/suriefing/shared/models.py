"""DB 테이블 정의 (SQLAlchemy 2.0). 스키마 변경은 반드시 alembic 마이그레이션으로 반영한다."""
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Index, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from suriefing.shared.database import Base
from suriefing.shared.time_utils import utcnow


# ── 사용자 ─────────────────────────────────────────────

class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    kakao_id: Mapped[int] = mapped_column(unique=True, index=True)
    nickname: Mapped[str] = mapped_column(String(50), default='수원이')
    profile_image: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_login_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    profile: Mapped['UserProfile'] = relationship(back_populates='user', cascade='all, delete-orphan', uselist=False)
    settings: Mapped['UserSettings'] = relationship(back_populates='user', cascade='all, delete-orphan', uselist=False)


class UserProfile(Base):
    """마이 > 내 정보. 공지 중요도·알림을 맞추는 데만 사용한다."""
    __tablename__ = 'user_profiles'

    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    affiliation: Mapped[str] = mapped_column(String(20), default='undergrad')   # undergrad|grad|staff
    major: Mapped[str | None] = mapped_column(String(100))
    enrollment_status: Mapped[str] = mapped_column(String(20), default='enrolled')  # enrolled|leave|graduated
    grade: Mapped[int | None] = mapped_column(Integer)                         # 1~4(학부), 5=초과학기, 대학원은 null
    dorm_resident: Mapped[bool] = mapped_column(Boolean, default=False)
    international_student: Mapped[bool] = mapped_column(Boolean, default=False)
    shuttle_user: Mapped[bool] = mapped_column(Boolean, default=False)          # 셔틀버스 이용
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates='profile')


class UserSettings(Base):
    """마이 > 앱 설정."""
    __tablename__ = 'user_settings'

    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    notify_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    theme: Mapped[str] = mapped_column(String(10), default='system')   # system|light|dark
    language: Mapped[str] = mapped_column(String(5), default='ko')     # ko|en

    user: Mapped[User] = relationship(back_populates='settings')


class PushSubscription(Base):
    """브라우저(PWA) 웹 푸시 구독. 한 사용자가 여러 기기를 가질 수 있다."""
    __tablename__ = 'push_subscriptions'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    endpoint: Mapped[str] = mapped_column(String(1000), unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    user_agent: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# ── 공지 ──────────────────────────────────────────────

class Channel(Base):
    """공지 채널(통합공지, 기숙사 ...). 홈 화면의 필터 칩과 1:1 (sort_order 순서로 표시)."""
    __tablename__ = 'channels'

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(50), unique=True)     # 크롤러 소스 키와 동일 (예: notice_main)
    name: Mapped[str] = mapped_column(String(50))                  # 화면 표시명
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    default_building: Mapped[str | None] = mapped_column(String(100))  # 이 채널 글은 기본으로 이 건물과 연결
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Post(Base):
    __tablename__ = 'posts'
    __table_args__ = (
        UniqueConstraint('channel_id', 'external_id', name='uq_post_channel_external'),
        Index('ix_posts_posted_at', 'posted_at'),
        Index('ix_posts_deadline', 'deadline'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey('channels.id'))
    external_id: Mapped[str] = mapped_column(String(100))          # 원본 사이트의 게시글 ID
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(1000))
    author: Mapped[str | None] = mapped_column(String(100))
    content: Mapped[str] = mapped_column(Text, default='')         # 본문 텍스트(HTML 제거)
    has_attachment: Mapped[bool] = mapped_column(Boolean, default=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)  # 원본의 '공지' 고정글
    posted_at: Mapped[datetime] = mapped_column(DateTime)          # UTC naive
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)  # 우리 DB에 처음 들어온 시각

    # ── AI 분석 결과 (분석 전에는 NULL) ──
    category: Mapped[str | None] = mapped_column(String(30))
    importance: Mapped[str] = mapped_column(String(15), default='normal')
    summary: Mapped[str | None] = mapped_column(String(500))
    deadline: Mapped[date | None] = mapped_column(Date)            # 마감일 = 대표 활동(is_primary)의 끝나는 날. 대표 활동이 없으면 null(규칙 기반 분석은 직접 뽑은 값)
    target: Mapped[dict] = mapped_column(JSON, default=dict)       # {affiliations, grades, majors, dorm_only, international_only, shuttle_only}
    analysis_model: Mapped[str | None] = mapped_column(String(100))
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime)

    channel: Mapped[Channel] = relationship()
    buildings: Mapped[list['Building']] = relationship(secondary='post_buildings', back_populates='posts')
    activities: Mapped[list['PostActivity']] = relationship(back_populates='post', cascade='all, delete-orphan', order_by='PostActivity.sort_order')


class PostActivity(Base):
    """공지 안의 활동 하나(AI 추출). 한 공지에 프로그램/행사가 여러 개면 활동별로 한 행씩. 일정에 담는 단위."""
    __tablename__ = 'post_activities'

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey('posts.id', ondelete='CASCADE'), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    title: Mapped[str] = mapped_column(String(100))                # 캘린더용 짧은 일정명
    # 활동은 일정 하나(날짜 또는 기간 하나)다. 신청 기간·합격자 발표·행사 일시는 각각 별도의 활동으로 저장한다.
    start_date: Mapped[date | None] = mapped_column(Date)          # 시작일 (세부 일정이 있으면 그중 가장 이른 날). 마감일만 있는 일정은 null
    end_date: Mapped[date | None] = mapped_column(Date)            # 종료일(하루면 null, 세부 일정이 있으면 가장 늦은 날). 마감일만 있으면 마감일
    start_time: Mapped[str | None] = mapped_column(String(5))      # '14:00' 시작일의 시각. 세부 일정이 있으면 null
    end_time: Mapped[str | None] = mapped_column(String(5))        # 종료일의 시각(날짜 하나에 '17:00까지'만 있으면 그 시각)
    location: Mapped[str | None] = mapped_column(String(100))      # 예: 미래혁신관 111호
    # 시설·행사 소식의 종류: power(정전)|water(단수)|network(인터넷)|construction(공사)|event(행사)|open(개방). 캠퍼스맵 '건물 소식'에 쓴다
    alert_kind: Mapped[str | None] = mapped_column(String(20))
    # 대표 활동: 신청·발표·납부처럼 한 가지 일을 단계로 나눈 공지에서 AI 가 고른 신청 활동(공지당 최대 1개).
    # 이 활동의 끝나는 날이 공지의 마감일(posts.deadline)이고, 공지의 '일정 추가' 버튼은 이 활동을 담는다.
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())

    post: Mapped[Post] = relationship(back_populates='activities')
    sessions: Mapped[list['PostActivitySession']] = relationship(back_populates='activity', cascade='all, delete-orphan',
                                                                 order_by='PostActivitySession.sort_order')
    buildings: Mapped[list['Building']] = relationship(secondary='activity_buildings')   # 활동의 관련 건물(세부 일정이 없을 때)


class ActivityBuilding(Base):
    """활동 ↔ 건물 (AI 가 활동마다 뽑은 관련 건물. 공지의 관련 건물(post_buildings)과는 따로 기록한다)."""
    __tablename__ = 'activity_buildings'

    activity_id: Mapped[int] = mapped_column(ForeignKey('post_activities.id', ondelete='CASCADE'), primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey('buildings.id', ondelete='CASCADE'), primary_key=True)


class SessionBuilding(Base):
    """세부 일정 ↔ 건물 (이 일정이 적용되는 건물)."""
    __tablename__ = 'session_buildings'

    session_id: Mapped[int] = mapped_column(ForeignKey('post_activity_sessions.id', ondelete='CASCADE'), primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey('buildings.id', ondelete='CASCADE'), primary_key=True)


class PostActivitySession(Base):
    """활동의 세부 일정 한 줄. 같은 활동이 날짜·시간·건물을 달리해 여러 번 있을 때(예: 건물별 단수, 일차별 정전) 쓴다.
    사용자는 활동 하나를 담고, 달력에는 세부 일정마다 한 줄씩 나온다."""
    __tablename__ = 'post_activity_sessions'

    id: Mapped[int] = mapped_column(primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey('post_activities.id', ondelete='CASCADE'), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)            # 하루면 null
    start_time: Mapped[str | None] = mapped_column(String(5))      # 시작일 시각 'HH:MM'
    end_time: Mapped[str | None] = mapped_column(String(5))        # 종료일 시각 (하루짜리면 그날의 끝 시각)
    location: Mapped[str | None] = mapped_column(String(200))      # 공지에 적힌 건물·장소 원문
    campus_wide: Mapped[bool] = mapped_column(Boolean, default=False)   # 본교 전체(특정 건물 없음)
    # 줄의 제목: 차수('1차', '2회차')나 줄마다 다른 이름('솔로 콘서트'). 건물·날짜만으로 구분되면(건물별 단수·석면조사) null
    label: Mapped[str | None] = mapped_column(String(100))

    activity: Mapped[PostActivity] = relationship(back_populates='sessions')
    buildings: Mapped[list['Building']] = relationship(secondary='session_buildings')


class PostRead(Base):
    """사용자가 상세를 열어 본 공지. 목록에서 읽은 공지를 흐리게 보여주는 데 쓴다."""
    __tablename__ = 'post_reads'

    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey('posts.id', ondelete='CASCADE'), primary_key=True)
    read_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class PostBookmark(Base):
    """사용자가 별표로 저장한 공지. '저장한 공지만 보기'에 쓴다."""
    __tablename__ = 'post_bookmarks'

    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey('posts.id', ondelete='CASCADE'), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class PostBuilding(Base):
    """공지 ↔ 건물 (캠퍼스맵의 '관련 공지')."""
    __tablename__ = 'post_buildings'

    post_id: Mapped[int] = mapped_column(ForeignKey('posts.id', ondelete='CASCADE'), primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey('buildings.id', ondelete='CASCADE'), primary_key=True)


# ── 캠퍼스맵 ───────────────────────────────────────────

class Building(Base):
    __tablename__ = 'buildings'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    category: Mapped[str] = mapped_column(String(30))              # 행정, 도서관, 복지·문화, 강의·연구 ...
    aliases: Mapped[list] = mapped_column(JSON, default=list)      # 공지 본문 매칭용 별칭
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
    description: Mapped[str | None] = mapped_column(String(300))

    posts: Mapped[list[Post]] = relationship(secondary='post_buildings', back_populates='buildings')


class UserBuilding(Base):
    """사용자가 '팔로우'한 건물."""
    __tablename__ = 'user_buildings'

    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey('buildings.id', ondelete='CASCADE'), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# ── 일정 ──────────────────────────────────────────────

class UserEvent(Base):
    """'내가 담은 일정'. 공지의 '+ 일정' 버튼 또는 직접 추가."""
    __tablename__ = 'user_events'
    __table_args__ = (UniqueConstraint('user_id', 'activity_id', name='uq_user_event_activity'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    post_id: Mapped[int | None] = mapped_column(ForeignKey('posts.id', ondelete='SET NULL'))
    activity_id: Mapped[int | None] = mapped_column(ForeignKey('post_activities.id', ondelete='SET NULL'))
    title: Mapped[str] = mapped_column(String(300))
    # start_date~end_date: 이 일정의 날짜(세부 일정이 있으면 그 전체 범위). 정렬·알림·겹침 조회의 기준. 활동을 담았다면 활동 시점의 사본이다.
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    start_time: Mapped[str | None] = mapped_column(String(5))
    end_time: Mapped[str | None] = mapped_column(String(5))
    location: Mapped[str | None] = mapped_column(String(100))
    alert_kind: Mapped[str | None] = mapped_column(String(20))
    # 세부 일정 사본 [{start_date,end_date,start_time,end_time,location,campus_wide,buildings:[{id,name}]}]. 있으면 달력에 세부 일정마다 한 줄이 나온다
    sessions: Mapped[list | None] = mapped_column(JSON)
    memo: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    post: Mapped[Post | None] = relationship()


class AcademicEvent(Base):
    """학사일정(학교 공식). 크롤러가 수집."""
    __tablename__ = 'academic_events'
    __table_args__ = (UniqueConstraint('title', 'start_date', name='uq_academic_title_start'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    start_date: Mapped[date] = mapped_column(Date, index=True)
    end_date: Mapped[date | None] = mapped_column(Date)


# ── 학식 ──────────────────────────────────────────────

class Cafeteria(Base):
    __tablename__ = 'cafeterias'

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(50), unique=True)      # student, staff ...
    name: Mapped[str] = mapped_column(String(50))                  # 학생식당
    location: Mapped[str | None] = mapped_column(String(100))      # 종합강의동
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Meal(Base):
    __tablename__ = 'meals'
    __table_args__ = (UniqueConstraint('cafeteria_id', 'date', 'meal_type', 'corner', name='uq_meal'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cafeteria_id: Mapped[int] = mapped_column(ForeignKey('cafeterias.id', ondelete='CASCADE'))
    date: Mapped[date] = mapped_column(Date, index=True)
    meal_type: Mapped[str] = mapped_column(String(10))             # breakfast|lunch|dinner
    corner: Mapped[str] = mapped_column(String(50), default='')    # Little Kitchen 등 (없으면 빈 문자열)
    menu: Mapped[list] = mapped_column(JSON, default=list)         # ['귀리밥', '소고기무국', ...]
    start_time: Mapped[str | None] = mapped_column(String(5))      # '11:00'
    end_time: Mapped[str | None] = mapped_column(String(5))
    price: Mapped[int | None] = mapped_column(Integer)

    cafeteria: Mapped[Cafeteria] = relationship()


# ── 알림 / 운영 ─────────────────────────────────────────

class NotificationLog(Base):
    """푸시 중복 발송 방지 + 발송 이력. dedup_key 예: 'post:12:new', 'event:5:D-1'."""
    __tablename__ = 'notification_logs'
    __table_args__ = (UniqueConstraint('user_id', 'dedup_key', name='uq_notification'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    dedup_key: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(300))
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CrawlRun(Base):
    """크롤러 실행 이력(소스별). 장애 확인용."""
    __tablename__ = 'crawl_runs'

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(50), index=True)
    status: Mapped[str] = mapped_column(String(10))                # success|partial|failed
    fetched: Mapped[int] = mapped_column(Integer, default=0)
    created: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime)
    finished_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
