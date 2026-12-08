"""指认：比对真凶 + 数据库事务（积分变更 / 房间结束 / 指认记录同时生效）。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import Accusation, Room, User
from ..schemas import AccusationIn, AccusationOut

router = APIRouter(prefix="/accusations", tags=["指认"])


@router.post("/{room_id}", response_model=AccusationOut)
def accuse(
    room_id: int,
    body: AccusationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target = body.target.strip()

    try:
        # 行级锁：防止同一玩家并发提交两次指认
        room = db.query(Room).filter(Room.id == room_id).with_for_update().first()
        if room is None:
            raise HTTPException(status_code=404, detail="房间不存在")
        if room.status != "playing":
            raise HTTPException(status_code=400, detail="房间不在进行中，无法指认")
        if user.id not in (room.players or []):
            raise HTTPException(status_code=403, detail="请先加入房间")

        exists = (
            db.query(Accusation)
            .filter(Accusation.room_id == room_id, Accusation.user_id == user.id)
            .first()
        )
        if exists is not None:
            raise HTTPException(status_code=400, detail="你在本房间已经指认过，机会只有一次")

        db_user = db.query(User).filter(User.id == user.id).with_for_update().first()

        # 真凶只在服务端内存中参与比对
        is_correct = target == room.true_culprit
        delta = settings.SCORE_CORRECT if is_correct else settings.SCORE_WRONG

        db_user.score += delta
        if is_correct:
            room.status = "finished"

        db.add(
            Accusation(
                room_id=room_id,
                user_id=user.id,
                target=target,
                is_correct=is_correct,
                score_delta=delta,
            )
        )

        # 事务提交：积分、房间状态、指认记录三者原子生效
        db.commit()
        db.refresh(db_user)
        db.refresh(room)

    except IntegrityError:
        # 唯一键兜底：并发重复指认
        db.rollback()
        raise HTTPException(status_code=400, detail="你在本房间已经指认过，机会只有一次")
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="指认处理失败，请稍后重试")

    message = (
        "指认成功！真相大白，整个谜境为你亮起烛火（积分 +10）"
        if is_correct
        else "指认失败，真凶仍在暗处注视着你（积分 -5）"
    )
    return AccusationOut(
        is_correct=is_correct,
        target=target,
        score_delta=delta,
        score=db_user.score,
        room_status=room.status,
        message=message,
    )
