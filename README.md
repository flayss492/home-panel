# Семейный хаб

```
family-hub/
├── backend/         FastAPI + SQLAlchemy + PostgreSQL (+ Dockerfile)
├── frontend/        React + Vite (+ Dockerfile, nginx)
├── telegram-bot/    Telegram-бот и HTTP-ручка уведомлений
├── notifications/   Сервис напоминаний (+ Dockerfile)
└── docker-compose.yml
```

## Запуск

### Docker (БД + бэкенд + фронт)

```bash
cp backend/.env.example backend/.env
cp notifications/.env.example notifications/.env
# NOTIFY_TOKEN в notifications/.env и telegram-bot/.env должен совпадать
# NOTIFY_CHAT_ID — id канала, куда бот имеет право писать
# для фронта на :8080 добавьте в CORS_ORIGINS http://localhost:8080
docker compose up -d --build
```

- Фронт: http://localhost:8080 (`/api` проксируется в контейнер backend)
- API: http://localhost:8000/docs

### Локально (только Postgres в Docker)

**1. База данных** — свой Postgres или через docker:
```bash
cp backend/.env.example backend/.env      # впишите свои креды
docker compose up -d db
```

**2. Бэкенд**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload             # http://localhost:8000/docs
```
Таблицы создаются автоматически при старте.

**3. Фронтенд**
```bash
cd frontend
npm install
npm run dev                               # http://localhost:5173
```

## Как расширять
- **Бэкенд:** новый модуль = папка в `backend/app/modules/<имя>/` (`models.py`, `schemas.py`, `router.py`) + одна строка в `modules/__init__.py`. Общие CRUD-функции — `core/crud.py`.
- **Фронтенд:** папка в `src/features/<имя>/` с `api.js` (`createResource`), страницей и виджетом; маршрут — в `App.jsx`, пункт меню — в `Layout.jsx`, виджет — в `pages/Dashboard.jsx`.
- **Авторизация:** Mini App в Telegram — `initData` проверяется на бэкенде, сессия в HttpOnly cookie. В `USERS` только разрешённые `telegram_user_id`; в `.env` нужны `TELEGRAM_BOT_TOKEN` и `SESSION_SECRET`. Снаружи Telegram API недоступен.
- **Миграции:** когда схема начнёт меняться, подключите Alembic вместо `create_all`.
- **Валюта:** `CURRENCY` в `frontend/src/lib/format.js`.
