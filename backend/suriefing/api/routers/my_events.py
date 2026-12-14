from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from suriefing.api.deps import get_current_user
from suriefing.api.schemas.schedule import EventCreateIn, EventOut
from suriefing.api.services.schedule import is_activity_event, mine_event
from suriefing.shared.database import get_db
from suriefing.shared.models import Post, PostActivity, User, UserEvent
from suriefing.shared.time_utils import today_kst

router = APIRouter(prefix='/me/events', tags=['my-events'])


def _add_activity(activity_id: int, response: Response, user: User, db: Session):
    """공지 안의 활동 하나를 일정으로 담는다(신청기한·활동일시·장소를 사본으로 저장)."""
    act = db.get(PostActivity, activity_id)
    if act is None:
        raise HTTPException(404, '활동을 찾을 수 없습니다.')
    existing = db.scalar(select(UserEvent).where(UserEvent.user_id == user.id, UserEvent.activity_id == act.id))
    if existing:
        response.status_code = status.HTTP_200_OK
        return mine_event(existing, today_kst())
    dates = [d for d in (act.apply_start, act.apply_end, act.start_date, act.end_date) if d]
    if not dates:
        raise HTTPException(422, '날짜가 없는 활동은 일정으로 담을 수 없습니다.')
    first, last = min(dates), max(dates)
    sessions = [dict(start_date=x.start_date.isoformat(), end_date=x.end_date.isoformat() if x.end_date else None, start_time=x.start_time,
                     end_time=x.end_time, location=x.location, campus_wide=x.campus_wide,
                     buildings=[dict(id=b.id, name=b.name) for b in x.buildings]) for x in act.sessions]
    ev = UserEvent(user_id=user.id, post_id=act.post_id, activity_id=act.id, title=act.title, start_date=first, end_date=last if last > first else None,
                   apply_start=act.apply_start, apply_end=act.apply_end, apply_start_time=act.apply_start_time, apply_end_time=act.apply_end_time,
                   activity_start=act.start_date, activity_end=act.end_date, start_time=act.start_time, end_time=act.end_time, location=act.location,
                   alert_kind=act.alert_kind, sessions=sessions or None)
    db.add(ev)
    db.commit()
    return mine_event(ev, today_kst())


@router.post('', response_model=EventOut, status_code=status.HTTP_201_CREATED, summary='일정 담기(공지의 "+ 일정" 버튼 또는 직접 추가)')
def add_event(body: EventCreateIn, response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    title, start, end = body.title, body.start_date, body.end_date
    if body.activity_id is not None:
        return _add_activity(body.activity_id, response, user, db)
    if body.post_id is not None:
        post = db.get(Post, body.post_id)
        if post is None:
            raise HTTPException(404, '공지를 찾을 수 없습니다.')
        existing = db.scalar(select(UserEvent).where(UserEvent.user_id == user.id, UserEvent.post_id == post.id,
                                                    UserEvent.activity_id.is_(None)))
        if existing:  # 이미 담음: 그대로 돌려준다(멱등)
            response.status_code = status.HTTP_200_OK
            return mine_event(existing, today_kst())
        title, start = title or post.title, start or post.deadline
    if not title or start is None:
        raise HTTPException(422, '제목과 날짜가 필요합니다. (마감일이 없는 공지는 start_date를 직접 보내세요)')
    if end and end < start:
        raise HTTPException(422, 'end_date는 start_date보다 빠를 수 없습니다.')
    ev = UserEvent(user_id=user.id, post_id=body.post_id, title=title, start_date=start, end_date=end, memo=body.memo)
    db.add(ev)
    db.commit()
    return mine_event(ev, today_kst())


def _drop_phase(ev: UserEvent, phase: str) -> bool:
    """활동 일정에서 한 줄(신청 기간 또는 활동 기간)만 지운다. 지울 줄이 없으면 False."""
    if phase == 'apply':
        if ev.apply_start is None and ev.apply_end is None:
            return False
        ev.apply_start = ev.apply_end = ev.apply_start_time = ev.apply_end_time = None
    else:
        if ev.activity_start is None:
            return False
        ev.activity_start = ev.activity_end = ev.start_time = ev.end_time = ev.location = ev.sessions = None
    dates = [d for d in (ev.apply_start, ev.apply_end, ev.activity_start, ev.activity_end) if d]
    if dates:   # 남은 줄의 기간으로 전체 기간을 다시 맞춘다(정렬·알림 기준)
        ev.start_date, ev.end_date = min(dates), (max(dates) if max(dates) > min(dates) else None)
    return True


@router.delete('/{event_id}', status_code=status.HTTP_204_NO_CONTENT, summary='담은 일정 삭제 (phase로 신청/활동 한 줄만 삭제)')
def delete_event(event_id: int, phase: str | None = Query(None, pattern='^(apply|activity)$', description='활동 일정의 한 줄만 삭제: apply(신청 기간) | activity(활동 기간). 없으면 일정 전체'),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ev = db.get(UserEvent, event_id)
    if ev is None or ev.user_id != user.id:
        raise HTTPException(404, '일정을 찾을 수 없습니다.')
    if phase and is_activity_event(ev):   # 활동 일정이 아니면 phase는 무시하고 전체 삭제
        if not _drop_phase(ev, phase):
            raise HTTPException(404, '해당 기간의 일정이 없습니다.')
        if is_activity_event(ev):         # 한 줄이 남았으면 남긴다
            db.commit()
            return
    db.delete(ev)
    db.commit()
