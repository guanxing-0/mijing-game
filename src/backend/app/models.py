from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)

from .database import Base


class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(32), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum("player", "admin", name="user_role"), nullable=False, default="player")
    score = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.now)


class Room(Base):
    __tablename__ = "room"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(64), nullable=False)
    background = Column(Text, nullable=False)
    suspects = Column(JSON, nullable=False, default=list)
    # 仅服务端指认比对使用，任何响应模型都不包含该字段
    true_culprit = Column(String(32), nullable=False)
    status = Column(
        Enum("waiting", "playing", "finished", name="room_status"),
        nullable=False,
        default="waiting",
    )
    # 已使用的“侦探直觉”求助次数（全房间共享，上限见 settings.HINT_LIMIT）
    hint_used = Column(Integer, nullable=False, default=0)
    players = Column(JSON, nullable=False, default=list)
    created_by = Column(Integer, ForeignKey("user.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)


class ChatLog(Base):
    __tablename__ = "chat_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    room_id = Column(Integer, ForeignKey("room.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    role = Column(Enum("player", "ai", "system", name="chat_role"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)


class Accusation(Base):
    __tablename__ = "accusation"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    room_id = Column(Integer, ForeignKey("room.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    target = Column(String(32), nullable=False)
    is_correct = Column(Boolean, nullable=False)
    score_delta = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
