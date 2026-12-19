from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from suriefing.api.deps import get_current_user, get_optional_user
from suriefing.api.schemas.post import PostDetailOut, PostListOut
from suriefing.api.services import post_presenter, post_query
from suriefing.api.services.post_presenter import UserPostState
from suriefing.shared.config import settings
from suriefing.shared.database import get_db
from suriefing.shared.enums import MAX_GRADE, Affiliation, PostSort
from suriefing.shared.models import Post, PostActivity, PostActivitySession, PostBookmark, PostRead, User, UserEvent

router = APIRouter(prefix='/posts', tags=['posts'])


def _user_state(db: Session, user: User | None) -> UserPostState | None:
    """로그인 사용자의 '담은 일정'·'읽음' 상태. 비로그인은 None(응답에서 saved/is_read 가 null)."""
    if not user:
        return None
    events = db.execute(select(UserEvent.post_id, UserEvent.id, UserEvent.activity_id, UserEvent.sessions)
                        .where(UserEvent.user_id == user.id, UserEvent.post_id.is_not(None)).order_by(UserEvent.id.desc())).all()
    read = db.scalars(select(PostRead.post_id).where(PostRead.user_id == user.id))
    bookmarked = db.scalars(select(PostBookmark.post_id).where(PostBookmark.user_id == user.id))
    return UserPostState(saved={post_id: event_id for post_id, event_id, activity_id, _ in events if activity_id is None},   # 공지 단위로 담은 일정 id
                         saved_activities={activity_id: event_id for _, event_id, activity_id, _ in events if activity_id is not None},
                         saved_sessions={activity_id: [x['id'] for x in sessions if x.get('id') is not None] for _, _, activity_id, sessions in events if activity_id is not None and sessions},
                         read=set(read),
                         bookmarked=set(bookmarked))


@router.get('', response_model=PostListOut, summary='공지 목록(홈)')
def list_posts(
    channel: str | None = Query(None, description='채널 key (예: dorm). 없으면 전체'),
    sort: PostSort = Query(PostSort.IMPORTANCE, description='importance(중요도순) | latest(최신순) | deadline(마감임박순)'),
    q: str | None = Query(None, min_length=1, max_length=100, description='제목/요약/본문 검색'),
    building_id: int | None = Query(None, description='캠퍼스맵: 이 건물 관련 공지만'),
    unread: bool = Query(False, description='true 면 읽지 않은 공지만(최근 UNREAD_DAYS 안, 로그인 필요)'),
    important: bool = Query(False, description='true 면 긴급·필수(중요) 공지만'),
    for_me: bool = Query(False, description='true 면 내 정보와 맞는(matches_me) 공지만. 대상이 전체인 공지는 빠지지만 건물/시설물 공지는 함께 나온다(로그인 필요)'),
    bookmarked: bool = Query(False, description='true 면 별표로 저장한 공지만(로그인 필요)'),
    affiliation: list[Affiliation] = Query([], description='대상자 필터(여러 개 가능, 하나라도 해당하면 통과): staff(교직원) | grad(대학원생) | undergrad(재학생). 대상 제한이 없는 공지도 포함'),
    grade: list[Annotated[int, Field(ge=1, le=MAX_GRADE)]] = Query([], description='재학생의 학년(여러 개 가능, 1~4, 5=초과학기). 없으면 모든 학년. grade 만 주면 재학생을 고른 것으로 본다'),
    page: int = Query(1, ge=1),
    size: int = Query(settings.default_page_size, ge=1, le=100),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if (unread or for_me or bookmarked) and not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, '로그인이 필요합니다.', headers={'WWW-Authenticate': 'Bearer'})
    profile = user.profile if user else None
    posts, total = post_query.list_posts(db, profile, channel=channel, q=q, sort=sort, page=page, size=size, building_id=building_id,
                                         unread_for=user.id if unread and user else None, important=important,
                                         for_me=for_me, bookmarked_by=user.id if bookmarked and user else None,
                                         affiliations=[a.value for a in affiliation], grades=sorted(set(grade)))
    state = _user_state(db, user)
    return PostListOut(items=[post_presenter.to_post_out(p, profile, state) for p in posts], total=total, page=page, size=size)


@router.get('/{post_id}', response_model=PostDetailOut, summary='공지 상세(AI 요약 + 본문)')
def get_post(post_id: int, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    post = db.scalar(select(Post).where(Post.id == post_id).options(selectinload(Post.channel), selectinload(Post.buildings), selectinload(Post.activities).selectinload(PostActivity.sessions).selectinload(PostActivitySession.buildings),
        selectinload(Post.activities).selectinload(PostActivity.buildings)))
    if post is None:
        raise HTTPException(404, '공지를 찾을 수 없습니다.')
    return post_presenter.to_post_detail(post, user.profile if user else None, _user_state(db, user))


@router.put('/{post_id}/read', status_code=status.HTTP_204_NO_CONTENT, summary='공지 읽음 처리(상세를 열 때 호출, 여러 번 불러도 안전)')
def mark_read(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if db.get(Post, post_id) is None:
        raise HTTPException(404, '공지를 찾을 수 없습니다.')
    if db.get(PostRead, (user.id, post_id)) is None:
        db.add(PostRead(user_id=user.id, post_id=post_id))
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put('/{post_id}/bookmark', status_code=status.HTTP_204_NO_CONTENT, summary='공지 별표 저장(여러 번 불러도 안전)')
def add_bookmark(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if db.get(Post, post_id) is None:
        raise HTTPException(404, '공지를 찾을 수 없습니다.')
    if db.get(PostBookmark, (user.id, post_id)) is None:
        db.add(PostBookmark(user_id=user.id, post_id=post_id))
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete('/{post_id}/bookmark', status_code=status.HTTP_204_NO_CONTENT, summary='공지 별표 해제(저장하지 않은 공지여도 204)')
def remove_bookmark(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(PostBookmark, (user.id, post_id))
    if row is not None:
        db.delete(row)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
