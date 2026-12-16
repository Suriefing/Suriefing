from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.deps import get_current_user
from suriefing.api.schemas.schedule import EventCreateIn, EventOut
from suriefing.api.services.post_presenter import schedule_activity
from suriefing.api.services.schedule import mine_event
from suriefing.shared.database import get_db
from suriefing.shared.models import Post, PostActivity, User, UserEvent
from suriefing.shared.time_utils import today_kst

router = APIRouter(prefix='/me/events', tags=['my-events'])


def _add_activity(activity_id: int, response: Response, user: User, db: Session, session_ids: list[int] | None = None):
    """공지 안의 활동 하나를 일정으로 담는다(일정명·날짜·시간·장소·세부 일정을 사본으로 저장).
    session_ids 를 주면 세부 일정 중 그것만 담고 일정의 기간도 그것으로 정한다(없으면 전체). 같은 활동은 한 번만 담기므로 이미 담았으면 그 일정을 그대로 돌려준다."""
    act = db.get(PostActivity, activity_id)
    if act is None:
        raise HTTPException(404, '활동을 찾을 수 없습니다.')
    existing = db.scalar(select(UserEvent).where(UserEvent.user_id == user.id, UserEvent.activity_id == act.id))
    if existing:
        response.status_code = status.HTTP_200_OK
        return mine_event(existing, today_kst())
    chosen = list(act.sessions)
    if session_ids is not None:
        if not act.sessions:
            raise HTTPException(422, '세부 일정이 없는 활동입니다. session_ids 없이 담아 주세요.')
        wanted = set(session_ids)
        chosen = [x for x in act.sessions if x.id in wanted]
        if not chosen or len(chosen) != len(wanted):
            raise HTTPException(422, '이 활동의 세부 일정이 아니거나 비어 있습니다. (활동의 sessions[].id 에서 고르세요)')
    if chosen:      # 세부 일정이 있으면 담는 세부 일정의 가장 이른 날~가장 늦은 날이 일정의 기간이다
        dates = [d for x in chosen for d in (x.start_date, x.end_date) if d]
    else:
        dates = [d for d in (act.start_date, act.end_date) if d]
    if not dates:
        raise HTTPException(422, '날짜가 없는 활동은 일정으로 담을 수 없습니다.')
    first, last = min(dates), max(dates)
    sessions = [dict(start_date=x.start_date.isoformat(), end_date=x.end_date.isoformat() if x.end_date else None, start_time=x.start_time,
                     end_time=x.end_time, location=x.location, campus_wide=x.campus_wide, label=x.label,
                     buildings=[dict(id=b.id, name=b.name) for b in x.buildings]) for x in chosen]
    start_time, end_time = act.start_time, act.end_time
    if act.start_date is None:     # 마감일만 있는 활동은 마감일·마감 시각을 일정의 시작일·시작 시각으로 담는다
        start_time, end_time = act.end_time, None
    ev = UserEvent(user_id=user.id, post_id=act.post_id, activity_id=act.id, title=act.title, start_date=first, end_date=last if last > first else None,
                   start_time=start_time, end_time=end_time, location=act.location,
                   alert_kind=act.alert_kind, sessions=sessions or None)
    db.add(ev)
    db.commit()
    return mine_event(ev, today_kst())


@router.post('', response_model=EventOut, status_code=status.HTTP_201_CREATED, summary='일정 담기(공지의 "+ 일정" 버튼은 대표 활동을 담는다 / 활동 버튼 / 직접 추가)')
def add_event(body: EventCreateIn, response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    title, start, end = body.title, body.start_date, body.end_date
    if body.activity_id is not None:
        return _add_activity(body.activity_id, response, user, db, body.session_ids)
    if body.post_id is not None:
        post = db.get(Post, body.post_id)
        if post is None:
            raise HTTPException(404, '공지를 찾을 수 없습니다.')
        legacy = db.scalar(select(UserEvent).where(UserEvent.user_id == user.id, UserEvent.post_id == post.id,
                                                  UserEvent.activity_id.is_(None)))
        if legacy:  # 이미 담음(대표 활동이 생기기 전에 담은 공지 일정 포함): 그대로 돌려준다(멱등)
            response.status_code = status.HTTP_200_OK
            return mine_event(legacy, today_kst())
        target = schedule_activity(post)
        if target:   # 공지의 '일정 추가'는 대표 활동(주로 신청 기간), 없으면 하나뿐인 활동을 담는다
            return _add_activity(target.id, response, user, db)
        title, start = title or post.title, start or post.deadline
    if not title or start is None:
        raise HTTPException(422, '제목과 날짜가 필요합니다. (마감일이 없는 공지는 start_date를 직접 보내세요)')
    if end and end < start:
        raise HTTPException(422, 'end_date는 start_date보다 빠를 수 없습니다.')
    ev = UserEvent(user_id=user.id, post_id=body.post_id, title=title, start_date=start, end_date=end, memo=body.memo)
    db.add(ev)
    db.commit()
    return mine_event(ev, today_kst())


@router.delete('/{event_id}', status_code=status.HTTP_204_NO_CONTENT, summary='담은 일정 삭제')
def delete_event(event_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ev = db.get(UserEvent, event_id)
    if ev is None or ev.user_id != user.id:
        raise HTTPException(404, '일정을 찾을 수 없습니다.')
    db.delete(ev)
    db.commit()
