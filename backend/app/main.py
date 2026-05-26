import json
import os
from contextlib import asynccontextmanager
from datetime import datetime

import redis
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import BigInteger, DateTime, String, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://taskbot:taskbot@postgres:5432/taskbot")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
VOICE_QUEUE = "voice_queue"
STATUSES = ("pending", "in_progress", "completed")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
redis_client = redis.from_url(REDIS_URL, decode_responses=True)


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    source: Mapped[str] = mapped_column(String(10), default="text")
    telegram_id: Mapped[int] = mapped_column(BigInteger, default=0)
    author: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TaskIn(BaseModel):
    title: str
    telegram_id: int = 0
    author: str | None = None
    source: str = "text"


class TaskPatch(BaseModel):
    status: str | None = None


class VoiceIn(BaseModel):
    telegram_id: int
    author: str | None = None
    chat_id: int
    file_id: str
    message_id: int


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def task_dict(t: Task) -> dict:
    return {
        "id": t.id,
        "title": t.title,
        "status": t.status,
        "source": t.source,
        "telegram_id": t.telegram_id,
        "author": t.author,
        "created_at": t.created_at.isoformat(),
    }


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/tasks")
def list_tasks(db: Session = Depends(get_db)):
    tasks = db.query(Task).order_by(Task.created_at.desc()).all()
    return [task_dict(t) for t in tasks]


@app.post("/api/tasks", status_code=201)
def create_task(body: TaskIn, db: Session = Depends(get_db)):
    task = Task(
        title=body.title.strip()[:500],
        telegram_id=body.telegram_id,
        author=body.author,
        source=body.source,
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task_dict(task)


@app.patch("/api/tasks/{task_id}")
def patch_task(task_id: int, body: TaskPatch, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(404, "Not found")
    if body.status and body.status in STATUSES:
        task.status = body.status
    db.commit()
    db.refresh(task)
    return task_dict(task)


@app.post("/api/voice/enqueue", status_code=202)
def enqueue_voice(body: VoiceIn):
    redis_client.rpush(VOICE_QUEUE, json.dumps(body.model_dump()))
    return {"ok": True}
