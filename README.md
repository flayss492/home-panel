# Семейный хаб

```
family-hub/
├── backend/    FastAPI + SQLAlchemy + PostgreSQL
├── frontend/   React + Vite
└── docker-compose.yml   (необязательно) Postgres для разработки
```

## Запуск

**1. База данных** — свой Postgres или через docker:
```bash
cp backend/.env.example backend/.env      # впишите свои креды
docker compose --env-file backend/.env up -d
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
- **Авторизация:** заглушка `hooks/useCurrentUser.js` на фронте; на бэкенде добавьте зависимость `get_current_user` в `core/`.
- **Миграции:** когда схема начнёт меняться, подключите Alembic вместо `create_all`.
- **Валюта:** `CURRENCY` в `frontend/src/lib/format.js`.
