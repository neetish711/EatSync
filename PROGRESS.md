# EatSync MVP — Build Progress

> **For new agents:** Read this file first. It tracks every completed and pending task.  
> Update it as you finish work. Check off items with `[x]` and add notes inline.  
> Branch: `claude/general-session-6uI09` | Repo: `neetish711/EatSync`

---

## Current Status

| Layer | Status | Notes |
|---|---|---|
| Database schema | ✅ Done | 10 tables, Alembic migration applied |
| Shared models | ✅ Done | Pydantic v2 models for all entities |
| ORM models | ✅ Done | SQLAlchemy 2.0 Mapped[] style, bug fixed (metadata reserved name) |
| DB repositories | ✅ Done | user, meal, accountability, reminder, grocery repos |
| Config/settings | ✅ Done | Pydantic BaseSettings, .env.example |
| Shared utils | ✅ Done | crypto, time_utils, token_counter, whatsapp_formatter |
| Shared prompts | ✅ Done | system_prompts.py, templates.py |
| FastAPI app | ✅ Done | main.py, 7 routers, CORS, Sentry, lifespan |
| Auth middleware | ✅ Done | JWT + Firebase token verification |
| Rate limiter | ✅ Done | Redis-backed per-IP rate limiting |
| WhatsApp router | ✅ Done | HMAC verify, GET challenge, POST webhook |
| Users router | ✅ Done | login, me, profile, preferences CRUD |
| Meals router | ✅ Done | CRUD for meal logs |
| Nutrition router | ✅ Done | goals, summary |
| Groceries router | ✅ Done | cart CRUD, approve/reject |
| Analytics router | ✅ Done | adherence trend, summary |
| Reminders router | ✅ Done | CRUD for reminder schedules |
| Working memory | ✅ Done | Redis ConversationBuffer, FSM state |
| User memory | ✅ Done | Mem0 wrapper, ≤500 token profiles |
| Semantic memory | ✅ Done | Qdrant async client, meal+adherence vectors |
| Memory manager | ✅ Done | Unified facade, asyncio.gather all 3 layers |
| Onboarding agent | ✅ Done | 8-step WhatsApp FSM, Redis state |
| Nutrition agent | ✅ Done | meal log, macro query, suggest |
| Grocery agent | ✅ Done | cart generation, Gemini Flash, approval flow |
| Reminder agent | ✅ Done | set/cancel/list via NLP |
| Accountability agent | ✅ Done | daily check, nudge, streak calc |
| Voice agent | ✅ Done | Exotel client, call window guard |
| Memory agent | ✅ Done | LangMem compression, stale session cleanup |
| Message router | ✅ Done | Intent classification → agent dispatch |
| Workflow graphs | ✅ Done | onboarding, nutrition, grocery, accountability, reminder |
| Celery app | ✅ Done | Factory, named queues, Beat schedule |
| Reminder tasks | ✅ Done | send_reminder, check_response |
| Accountability tasks | ✅ Done | daily_adherence_check, weekly_report |
| Grocery tasks | ✅ Done | replenishment_check, cart_expiry_cleanup |
| Memory tasks | ✅ Done | compress_stale_sessions |
| Voice tasks | ✅ Done | trigger_escalation_call |
| Docker Compose | ✅ Done | api + worker + beat + postgres + redis + qdrant |
| Dockerfiles | ✅ Done | Dockerfile.api, Dockerfile.worker |
| Railway config | ✅ Done | railway.toml |
| Infra scripts | ✅ Done | seed_db.py, init_qdrant.py |
| Next.js app shell | ✅ Done | layout, globals.css, providers |
| Login page | ✅ Done | Firebase phone OTP |
| Dashboard page | ✅ Done | 3 stat cards, ISR 30s |
| Meals page | ✅ Done | date picker, meal cards, macro summary |
| Groceries page | ✅ Done | cart display, approve/reject buttons |
| Analytics page | ✅ Done | adherence table, period selector |
| Profile page | ✅ Done | account info + preferences |
| Next.js hooks | ✅ Done | useMeals, useAdherence, useGroceries |
| API client | ✅ Done | typed fetch wrapper |
| Sidebar | ✅ Done | nav with active state |

---

## Local Dev Environment

| Service | Status | URL |
|---|---|---|
| PostgreSQL 16 | ✅ Running | localhost:5432 |
| Redis 7 | ✅ Running | localhost:6379 |
| FastAPI API | ✅ Running | http://localhost:8000 |
| Celery worker | ✅ Running | 16 tasks registered |
| Celery beat | ❌ Not started | `uv run celery -A workers.celery_app beat -l info` |
| Next.js dashboard | ❌ Not started | `cd apps/web && npm install && npm run dev` (localhost:3000) |
| Qdrant | ❌ Not started (Docker Hub 503) | localhost:6333 |

**Start commands:**
```bash
# API (already running as background process)
DATABASE_URL=postgresql+asyncpg://eatsync:eatsync_dev@localhost:5432/eatsync \
REDIS_URL=redis://localhost:6379/0 QDRANT_URL=http://localhost:6333 \
SECRET_KEY=dev_secret_key_32_chars_minimum_ ENVIRONMENT=development \
uv run uvicorn services.api.main:app --host 0.0.0.0 --port 8000 --reload

# Worker
uv run celery -A workers.celery_app worker -l info -Q default,reminders,voice,accountability,memory

# Beat
uv run celery -A workers.celery_app beat -l info
```

---

## What Is NOT Yet Done (Pending Work)

### High Priority — needed for first real WhatsApp test
- [ ] **Integration test end-to-end**: Send WhatsApp webhook → onboarding FSM → DB write
- [ ] **Celery worker startup validation**: confirm tasks load without import errors  
- [ ] **`indian_foods.py` data**: currently empty/stub — needs ~50 common Indian foods with macros
- [ ] **Instamart mock client** (`agents/grocery/instamart_client.py`): currently empty stub
- [ ] **WhatsApp template registration**: submit meal/hydration reminder templates to Meta
- [ ] **ngrok / Railway deploy**: expose local API as public URL for Meta webhook registration
- [ ] **Meta webhook registration**: register `POST /api/v1/webhook/whatsapp` with Meta developer console

### Medium Priority — Week 2
- [ ] **Qdrant startup**: Docker Hub intermittently 503; try again or use local binary
- [ ] **Celery beat schedule smoke test**: confirm `run_daily_adherence_check` fires correctly
- [ ] **`alembic.ini` location**: currently requires `-c shared/db/migrations/alembic.ini` flag — add `alembic.ini` symlink at repo root
- [ ] **`apps/web` npm install + build check**: not yet validated TypeScript compiles clean
- [ ] **shadcn/ui components**: `Sidebar.tsx` uses `cn()` from `lib/utils` which needs `clsx` + `tailwind-merge` — already in package.json, just needs npm install

### Lower Priority — Month 1
- [ ] **ElevenLabs TTS** for voice calls (Exotel mock currently)
- [ ] **Real Instamart API** integration (mock for MVP)
- [ ] **Photo meal logging** (Gemini Vision)
- [ ] **Razorpay subscription billing**
- [ ] **30-day analytics charts** (Recharts already in package.json)
- [ ] **WhatsApp group accountability circles**

---

## Known Bugs Fixed
- `shared/db/orm_models.py`: `metadata` reserved in SQLAlchemy — renamed to `session_metadata`/`record_metadata` ✅
- `agents/memory_agent/compression.py`: `get_history()` → `get_messages()` ✅
- `agents/voice/agent.py`: added `voice_agent` alias alongside `voice_escalation_agent` ✅
- `workers/tasks/memory_tasks.py`: fixed `compress_session(user_id, phone)` → `compress_session(phone, user_id)` ✅
- `workflows/grocery_agent.py`: missing file created ✅

## Known Issues Open
- Celery worker running ✅ (all 16 tasks registered)
- Qdrant not running (Docker Hub 503 — retry or use local binary)
- WhatsApp WEBHOOK_SECRET not set in .env — set it when registering Meta webhook
- Next.js dashboard npm install not yet run

---

## Git Log
```
5978d6d fix: rename reserved 'metadata' ORM column names
8c775b7 feat: add agents, workflows, workers, infra, and Next.js dashboard  
12e040f feat: add project foundation, shared module, and services layer
```

---

## Next Recommended Actions (in order)
1. Fill `agents/nutrition/indian_foods.py` with real Indian food data (~50 entries)
2. Start Celery worker and fix any import errors
3. Write integration test for WhatsApp → onboarding → DB flow
4. Start Next.js dashboard and fix TypeScript errors
5. Deploy to Railway + register Meta webhook
