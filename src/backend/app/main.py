from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import SessionLocal
from .models import User
from .routers import accusation, auth, chat, rooms
from .security import hash_password


def _ensure_admin() -> None:
    """首次启动时自动创建管理员账号；表未初始化时给出明确提示。"""
    db = SessionLocal()
    try:
        exists = db.query(User).filter(User.username == settings.ADMIN_USERNAME).first()
        if exists is None:
            db.add(
                User(
                    username=settings.ADMIN_USERNAME,
                    password_hash=hash_password(settings.ADMIN_PASSWORD),
                    role="admin",
                    score=0,
                )
            )
            db.commit()
            print(f"[启动] 已创建管理员账号：{settings.ADMIN_USERNAME}")
    except Exception as exc:
        print(f"[启动] 管理员初始化失败，请先执行 src/init.sql：{exc}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    _ensure_admin()
    yield


app = FastAPI(title=f"{settings.APP_NAME} API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(rooms.router, prefix=settings.API_PREFIX)
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(accusation.router, prefix=settings.API_PREFIX)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}
