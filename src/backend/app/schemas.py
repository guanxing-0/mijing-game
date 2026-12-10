from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ---------------- 用户 ----------------
class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=64)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: str
    score: int


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------------- 房间 ----------------
class Suspect(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    persona: str = Field(default="", max_length=200)


class RoomCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    background: str = Field(min_length=10, max_length=4000)
    suspects: List[Suspect] = Field(min_length=2, max_length=10)
    true_culprit: str = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def _validate_culprit(self):
        names = [s.name.strip() for s in self.suspects]
        if len(set(names)) != len(names):
            raise ValueError("嫌疑人姓名不能重复")
        if self.true_culprit.strip() not in names:
            raise ValueError("真实凶手必须是嫌疑人之一")
        return self


class RoomOut(BaseModel):
    id: int
    name: str
    background: str
    suspects: List[Suspect]
    status: str
    player_count: int
    joined: bool
    hint_remaining: int
    created_at: datetime


class RoomDetail(RoomOut):
    accused: bool = False


# ---------------- 对话 ----------------
class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    username: Optional[str] = None
    created_at: datetime


class ChatIn(BaseModel):
    content: str = Field(min_length=1, max_length=500)


class ChatOut(BaseModel):
    player_message: MessageOut
    ai_message: MessageOut


# ---------------- 剧本生成 ----------------
class ScriptGenerateIn(BaseModel):
    difficulty: Literal["easy", "normal", "hard"]


class ScriptGenerateOut(BaseModel):
    name: str
    background: str
    # 形如 ["沈墨|沉默寡言的钟表匠", ...]
    suspects: List[str]
    true_culprit: str


# ---------------- 求助线索 ----------------
class HintOut(BaseModel):
    ai_message: MessageOut
    hint_remaining: int


# ---------------- 指认 ----------------
class AccusationIn(BaseModel):
    target: str = Field(min_length=1, max_length=32)


class AccusationOut(BaseModel):
    is_correct: bool
    target: str
    score_delta: int
    score: int
    room_status: str
    message: str


class AccusationRecordOut(BaseModel):
    id: int
    username: str
    target: str
    is_correct: bool
    score_delta: int
    created_at: datetime
