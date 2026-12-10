"""玩家发言：内容拦截 → 落库 → DeepSeek 对抗回复 → 落库。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import ChatLog, Room, User
from ..schemas import ChatIn, ChatOut, HintOut, MessageOut
from ..services.llm import generate_hint, generate_reply
from ..services.moderation import check_input

router = APIRouter(prefix="/chat", tags=["对话"])


def _to_message(log: ChatLog, username=None) -> MessageOut:
    return MessageOut(
        id=log.id,
        role=log.role,
        content=log.content,
        username=username,
        created_at=log.created_at,
    )


@router.post("/{room_id}", response_model=ChatOut)
async def send_message(
    room_id: int,
    body: ChatIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = db.get(Room, room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="房间不存在")
    if room.status != "playing":
        raise HTTPException(status_code=400, detail="房间不在进行中，无法发言")
    if user.id not in (room.players or []):
        raise HTTPException(status_code=403, detail="请先加入房间")

    content = body.content.strip()
    error = check_input(content)
    if error:
        raise HTTPException(status_code=400, detail=error)

    player_log = ChatLog(room_id=room_id, user_id=user.id, role="player", content=content)
    db.add(player_log)
    db.commit()
    db.refresh(player_log)

    # 取最近若干条对话作为上下文（包含本次发言）
    recent = (
        db.query(ChatLog)
        .filter(ChatLog.room_id == room_id, ChatLog.role.in_(["player", "ai"]))
        .order_by(ChatLog.id.desc())
        .limit(20)
        .all()
    )
    recent.reverse()
    history = [
        {"role": "assistant" if log.role == "ai" else "user", "content": log.content}
        for log in recent
    ]

    reply = await generate_reply(room, history)

    ai_log = ChatLog(room_id=room_id, user_id=None, role="ai", content=reply)
    db.add(ai_log)
    db.commit()
    db.refresh(ai_log)

    return ChatOut(
        player_message=_to_message(player_log, user.username),
        ai_message=_to_message(ai_log),
    )


@router.post("/{room_id}/hint", response_model=HintOut)
async def ask_hint(
    room_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """玩家使用“侦探直觉”：扣减全房间共享次数，并让 AI 给出不剧透的调查方向。"""
    # 行级锁：并发点击时保证额度只扣减一次，不会超发
    room = db.query(Room).filter(Room.id == room_id).with_for_update().first()
    if room is None:
        raise HTTPException(status_code=404, detail="房间不存在")
    if room.status != "playing":
        raise HTTPException(status_code=400, detail="房间不在进行中，无法求助")
    if user.id not in (room.players or []):
        raise HTTPException(status_code=403, detail="请先加入房间")
    if (room.hint_used or 0) >= settings.HINT_LIMIT:
        db.rollback()
        raise HTTPException(status_code=400, detail="本局求助次数已用完")

    used = (room.hint_used or 0) + 1
    room.hint_used = used
    db.commit()  # 先落库扣减额度，避免 AI 调用超时期间被重复消费

    recent = (
        db.query(ChatLog)
        .filter(ChatLog.room_id == room_id, ChatLog.role.in_(["player", "ai"]))
        .order_by(ChatLog.id.desc())
        .limit(20)
        .all()
    )
    recent.reverse()
    history = [
        {"role": "assistant" if log.role == "ai" else "user", "content": log.content}
        for log in recent
    ]

    reply = await generate_hint(room, history)

    ai_log = ChatLog(room_id=room_id, user_id=None, role="ai", content=reply)
    db.add(ai_log)
    db.commit()
    db.refresh(ai_log)

    return HintOut(
        ai_message=_to_message(ai_log),
        hint_remaining=max(0, settings.HINT_LIMIT - used),
    )
