# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Primary:** One household organizer — the person who keeps plans, lists, and spending visible for everyone else.

**Secondary:** Other family members who mostly **view** the dashboard and **tick off** items (shopping, tasks) without owning setup or structure.

**Situation:** Day-to-day coordination at home; data should stay current for everyone without re-sharing screenshots or duplicate lists.

## Product Purpose

**Семейный хаб** is a shared household control surface: tasks, shopping list, expense tracking, and upcoming events in one place, with a dashboard that summarizes what matters now.

**Success looks like:** the organizer maintains one source of truth on their VPS; family members open the same hub and see live updates; routine coordination (what to buy, what’s due, what’s coming, what was spent) takes less friction than scattered apps or chats.

## Positioning

Built for **live shared household data** on infrastructure the family controls — not a generic personal todo app. The differentiator is synchronized, multi-person use on a **self-hosted** stack (FastAPI + Postgres + React), with room to grow into real per-member identity and permissions.

## Operating Context

- **Language & locale:** Russian UI (`lang="ru"`); dates and copy follow Russian household norms. Currency is configurable in `frontend/src/lib/format.js` (`CURRENCY`).
- **Deployment:** Self-hosted on a **VPS or server the operator controls** (not a managed SaaS product in the current scope).
- **Typical access:** Browser on phones, tablets, and optionally a fixed **home panel** display; dashboard-first layout assumes glanceable household status.
- **Extension model:** New backend module under `backend/app/modules/`; new frontend feature under `frontend/src/features/` with route, nav item, and optional dashboard widget (see `README.md`).

## Capabilities and Constraints

**Shipped capabilities (current codebase):**

| Area | What it does |
|------|----------------|
| Dashboard | Greeting + widgets for tasks (today), expenses (30 days), upcoming events, open shopping items |
| Tasks | Create, complete, due dates, today vs all filter |
| Shopping | Shared list, quantities, clear purchased items |
| Expenses | Log spending by category, monthly roll-up and category bars |
| Events | Upcoming events grouped by day |

**Known constraints & gaps:**

- **Authentication / members:** Stub on the frontend (`frontend/src/hooks/useCurrentUser.js`); backend has no `get_current_user` yet. Multi-member **shared realtime** is the product direction but **per-user identity, roles, and authorization are undecided and not implemented**.
- **Data isolation:** Single shared dataset today until auth exists.
- **Schema migrations:** `create_all` on startup; Alembic planned when schema changes accelerate.
- **Backend dependency:** Frontend expects `/api` (Vite dev proxy → `localhost:8000`).

**Terminology (in-product):** «Главная», «Список покупок», «Траты», «Список дел», «События»; brand string «Семейный хаб».

## Brand Commitments

- Product name: **Семейный хаб** (also `family-hub` in package naming).
- Voice: plain, helpful Russian — household tool, not enterprise software.
- Visual maturity exists in the frontend (custom type, module accent colors) but visual authority is **not** documented in DESIGN.md yet.

## Evidence on Hand

- Repository README with runbooks: `README.md`.
- No marketing testimonials, case studies, or production usage metrics — **do not fabricate**.
- Placeholder display name «Юзер» until real accounts exist.

## Product Principles

1. **One source of truth** — Prefer a single shared hub over duplicating lists in chat or notes.
2. **Glanceable for the household** — Dashboard and widgets should answer “what’s next?” quickly.
3. **Operator-owned hosting** — Design for VPS/self-host; privacy and control beat third-party SaaS defaults.
4. **Honest sync** — When the API is down or loading, show real status (loading/error), not fake empty states.
5. **Grow by modules** — New household concerns should follow the established backend module + frontend feature pattern.

## Accessibility & Inclusion

No binding compliance target was set in product interview. Interface is Russian-language web; continue toward WCAG AA contrast and keyboard use as implementation matures.