"""房间：管理员建案、玩家加入、大厅列表、聊天记录、管理员指认记录。"""

from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user, require_admin
from ..models import Accusation, ChatLog, Room, User
from ..schemas import (
    AccusationRecordOut,
    MessageOut,
    RoomCreate,
    RoomDetail,
    RoomOut,
    ScriptGenerateIn,
    ScriptGenerateOut,
)
from ..services.llm import generate_script

router = APIRouter(prefix="/rooms", tags=["房间"])


def _room_payload(room: Room, user: User, accused: bool = False) -> dict:
    players = room.players or []
    data = {
        "id": room.id,
        "name": room.name,
        "background": room.background,
        # suspects 为 [{name, persona}]，不含 true_culprit
        "suspects": room.suspects or [],
        "status": room.status,
        "player_count": len(players),
        "joined": user.id in players,
        "hint_remaining": max(0, settings.HINT_LIMIT - (room.hint_used or 0)),
        "created_at": room.created_at,
        "accused": accused,
    }
    return data


def _get_room(db: Session, room_id: int) -> Room:
    room = db.get(Room, room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="房间不存在")
    return room


@router.get("", response_model=List[RoomOut])
def list_rooms(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 已结束（含管理员强制关闭）的房间不再出现在大厅
    rooms = (
        db.query(Room)
        .filter(Room.status != "finished")
        .order_by(Room.id.desc())
        .limit(50)
        .all()
    )
    return [RoomOut(**_room_payload(room, user)) for room in rooms]


@router.post("", response_model=RoomOut, status_code=201)
def create_room(
    body: RoomCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    room = Room(
        name=body.name.strip(),
        background=body.background.strip(),
        suspects=[{"name": s.name.strip(), "persona": s.persona.strip()} for s in body.suspects],
        true_culprit=body.true_culprit.strip(),
        status="waiting",
        players=[],
        created_by=admin.id,
    )
    db.add(room)
    db.commit()
    db.refresh(room)
    return RoomOut(**_room_payload(room, admin))


@router.post("/generate", response_model=ScriptGenerateOut)
async def generate_room_script(
    body: ScriptGenerateIn,
    _: User = Depends(require_admin),
):
    """管理员按难度调用 DeepSeek 生成完整剧本，供前端回填创建表单。"""
    try:
        return ScriptGenerateOut(**await generate_script(body.difficulty))
    except RuntimeError as exc:
        if str(exc) == "NO_API_KEY":
            raise HTTPException(status_code=503, detail="未配置 DeepSeek API Key，暂时无法生成剧本")
        raise HTTPException(status_code=502, detail="剧本生成失败，请稍后重试")
    except ValueError:
        raise HTTPException(status_code=502, detail="剧本生成失败，请稍后重试")


@router.get("/closed", response_model=List[RoomOut])
def list_closed_rooms(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """管理员查看已结束（含被强制关闭）的历史房间。"""
    rooms = (
        db.query(Room)
        .filter(Room.status == "finished")
        .order_by(Room.id.desc())
        .limit(50)
        .all()
    )
    return [RoomOut(**_room_payload(room, admin)) for room in rooms]


@router.delete("/{room_id}", status_code=204)
def close_room(
    room_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """管理员强制关闭房间：保留数据，将状态置为 finished 并从大厅隐藏。"""
    room = db.get(Room, room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="房间不存在")
    room.status = "finished"
    db.commit()
    return Response(status_code=204)


@router.get("/{room_id}", response_model=RoomDetail)
def get_room(
    room_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = _get_room(db, room_id)
    accused = (
        db.query(Accusation.id)
        .filter(Accusation.room_id == room_id, Accusation.user_id == user.id)
        .first()
        is not None
    )
    return RoomDetail(**_room_payload(room, user, accused))


@router.post("/{room_id}/join", response_model=RoomDetail)
def join_room(
    room_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = _get_room(db, room_id)
    if room.status == "finished":
        raise HTTPException(status_code=400, detail="本局已结束，无法加入")

    players = list(room.players or [])
    if user.id not in players:
        players.append(user.id)
        room.players = players
        if room.status == "waiting":
            room.status = "playing"
        db.add(
            ChatLog(
                room_id=room.id,
                user_id=user.id,
                role="system",
                content=f"玩家「{user.username}」推开了谜境的大门。",
            )
        )
        db.commit()
        db.refresh(room)

    accused = (
        db.query(Accusation.id)
        .filter(Accusation.room_id == room_id, Accusation.user_id == user.id)
        .first()
        is not None
    )
    return RoomDetail(**_room_payload(room, user, accused))


@router.get("/{room_id}/messages", response_model=List[MessageOut])
def list_messages(
    room_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = _get_room(db, room_id)
    if user.role != "admin" and user.id not in (room.players or []):
        raise HTTPException(status_code=403, detail="请先加入房间")

    rows = (
        db.query(ChatLog, User.username)
        .outerjoin(User, ChatLog.user_id == User.id)
        .filter(ChatLog.room_id == room_id)
        .order_by(ChatLog.id.asc())
        .limit(300)
        .all()
    )
    return [
        MessageOut(
            id=log.id,
            role=log.role,
            content=log.content,
            username=username,
            created_at=log.created_at or datetime.now(),
        )
        for log, username in rows
    ]


@router.get("/{room_id}/accusations", response_model=List[AccusationRecordOut])
def list_accusations(
    room_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    _get_room(db, room_id)
    rows = (
        db.query(Accusation, User.username)
        .join(User, Accusation.user_id == User.id)
        .filter(Accusation.room_id == room_id)
        .order_by(Accusation.id.desc())
        .all()
    )
    return [
        AccusationRecordOut(
            id=record.id,
            username=username,
            target=record.target,
            is_correct=bool(record.is_correct),
            score_delta=record.score_delta,
            created_at=record.created_at,
        )
        for record, username in rows
    ]
