import asyncio
import os

import httpx
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message

API = os.getenv("API_BASE_URL", "http://api:8000").rstrip("/")
bot = Bot(os.environ["TELEGRAM_BOT_TOKEN"])
dp = Dispatcher()


@dp.message(CommandStart())
async def start(msg: Message):
    await msg.answer("Отправь текст или голосовое — создам задачу.")


@dp.message(F.text & ~F.text.startswith("/"))
async def text_task(msg: Message):
    user = msg.from_user
    if not user:
        return
    async with httpx.AsyncClient() as c:
        r = await c.post(
            f"{API}/api/tasks",
            json={
                "title": (msg.text or "")[:500],
                "telegram_id": user.id,
                "author": user.first_name or user.username,
                "source": "text",
            },
        )
    if r.is_success:
        t = r.json()
        await msg.answer(f"✅ #{t['id']} {t['title']}")
    else:
        await msg.answer("❌ Ошибка")


@dp.message(F.voice)
async def voice_task(msg: Message):
    user, voice = msg.from_user, msg.voice
    if not user or not voice:
        return
    wait = await msg.answer("🎙 Обрабатываю…")
    async with httpx.AsyncClient() as c:
        r = await c.post(
            f"{API}/api/voice/enqueue",
            json={
                "telegram_id": user.id,
                "author": user.first_name or user.username,
                "chat_id": msg.chat.id,
                "file_id": voice.file_id,
                "message_id": wait.message_id,
            },
        )
    await wait.edit_text("🎙 В очереди…" if r.is_success else "❌ Ошибка")


if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
