# AI Task Bot

Telegram (текст/голос) + дашборд Kanban. Docker Compose.

## Запуск

```bash
cp .env.example .env
# TELEGRAM_BOT_TOKEN, OPENAI_API_KEY

docker compose up --build
```

- Dashboard: http://localhost:3000
- API: http://localhost:8000

## Структура

```
backend/app/main.py   — всё API + БД в одном файле
bot/main.py           — Telegram бот
worker/worker.py      — Whisper + очередь Redis
frontend/app/page.tsx — Kanban (polling 3 сек)
```

## Локально

```bash
docker compose up postgres redis -d
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload
cd worker && pip install -r requirements.txt && python worker.py
cd bot && pip install -r requirements.txt && python main.py
cd frontend && npm i && npm run dev
```
