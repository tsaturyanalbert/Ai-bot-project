import json
import os
import tempfile

import httpx
import redis
from openai import OpenAI

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
API = os.getenv("API_BASE_URL", "http://api:8000").rstrip("/")
TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
QUEUE = "voice_queue"

r = redis.from_url(REDIS_URL, decode_responses=True)
ai = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def tg(method: str, **data):
    httpx.post(f"https://api.telegram.org/bot{TOKEN}/{method}", json=data, timeout=30)


def process(raw: str):
    p = json.loads(raw)
    chat_id, msg_id, file_id = p["chat_id"], p["message_id"], p["file_id"]
    try:
        info = httpx.get(
            f"https://api.telegram.org/bot{TOKEN}/getFile",
            params={"file_id": file_id},
            timeout=30,
        ).json()["result"]
        path = info["file_path"]
        audio = httpx.get(
            f"https://api.telegram.org/file/bot{TOKEN}/{path}", timeout=60
        ).content

        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f:
            f.write(audio)
            tmp = f.name

        with open(tmp, "rb") as f:
            text = ai.audio.transcriptions.create(
                model="whisper-1", file=f, response_format="text"
            ).strip()

        task = httpx.post(
            f"{API}/api/tasks",
            json={
                "title": text[:500] or "Голосовая задача",
                "telegram_id": p["telegram_id"],
                "author": p.get("author"),
                "source": "voice",
            },
            timeout=30,
        ).json()

        tg(
            "editMessageText",
            chat_id=chat_id,
            message_id=msg_id,
            text=f"✅ #{task['id']} {task['title']}",
        )
    except Exception as e:
        tg(
            "editMessageText",
            chat_id=chat_id,
            message_id=msg_id,
            text=f"❌ {e}",
        )


print("Worker started")
while True:
    item = r.blpop(QUEUE, timeout=5)
    if item:
        process(item[1])
