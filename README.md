# EatSync

WhatsApp-first AI nutrition, grocery automation, and accountability platform for busy professionals in India.

## Stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12 + FastAPI |
| Orchestration | LangGraph 0.2+ |
| LLM (primary) | Gemini 1.5 Flash |
| LLM (extraction) | GPT-4o-mini |
| Memory | Mem0 + Qdrant + Redis |
| Queue | Celery 5 + Redis |
| Database | PostgreSQL 16 |
| WhatsApp | Meta Cloud API |
| Voice | Exotel |
| Frontend | Next.js 14 + shadcn/ui |
| Deployment | Railway + Vercel |

## Quick Start

```bash
# 1. Copy env vars
cp .env.example .env
# Edit .env with your API keys

# 2. Start local infrastructure
docker compose -f infra/docker-compose.yml up -d

# 3. Run DB migrations
uv run alembic upgrade head

# 4. Start API
uv run uvicorn services.api.main:app --reload

# 5. Start workers (separate terminal)
uv run celery -A workers.celery_app worker --loglevel=info

# 6. Start frontend (separate terminal)
cd apps/web && npm install && npm run dev
```

## Monorepo Structure

```
agents/         AI agents (Onboarding, Nutrition, Grocery, Reminder, Accountability, Voice, Memory)
apps/
  web/          Next.js 14 dashboard
  whatsapp-bot/ WhatsApp webhook entry point
infra/          Docker, Railway, and deployment scripts
services/
  api/          FastAPI application
  memory/       3-layer memory (Redis + Mem0 + Qdrant)
shared/         Models, DB, utils, prompts (shared across all services)
workers/        Celery workers and beat schedule
workflows/      LangGraph workflow definitions
```

## Token Budget

~1,450 tokens per WhatsApp turn → ~$0.0012/user/day at 100 users ($3.60/month).

## Environment Variables

See `.env.example` for all required configuration.
