import logging
from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sentry_sdk.integrations.fastapi import FastApiIntegration

from shared.config import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- startup ----
    if settings.sentry_dsn:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            traces_sample_rate=0.1,
            integrations=[FastApiIntegration()],
            environment=settings.environment,
        )
        logger.info("Sentry initialised")

    logger.info(
        "EatSync API starting — environment=%s", settings.environment
    )

    # Verify DB connectivity on startup
    try:
        from sqlalchemy import text
        from shared.db.session import async_session_factory

        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        logger.info("Database connection verified")
    except Exception as exc:
        logger.error("Database connection failed on startup: %s", exc)

    yield

    # ---- shutdown ----
    logger.info("EatSync API shutting down")


app = FastAPI(
    title="EatSync API",
    version="0.1.0",
    description="WhatsApp-first AI nutrition platform",
    lifespan=lifespan,
)

# ---- CORS ----
_origins = ["http://localhost:3000"]
if settings.vercel_url:
    _origins.append(settings.vercel_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- Routers ----
from services.api.routers import (  # noqa: E402
    analytics,
    groceries,
    meals,
    nutrition,
    reminders,
    users,
    whatsapp,
)

app.include_router(whatsapp.router, tags=["whatsapp"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(meals.router, prefix="/api/v1", tags=["meals"])
app.include_router(nutrition.router, prefix="/api/v1", tags=["nutrition"])
app.include_router(groceries.router, prefix="/api/v1", tags=["groceries"])
app.include_router(analytics.router, prefix="/api/v1", tags=["analytics"])
app.include_router(reminders.router, prefix="/api/v1", tags=["reminders"])


# ---- Health ----
@app.get("/health", tags=["health"])
async def health() -> dict:
    return {"status": "ok", "environment": settings.environment}


# ---- Global exception handler ----
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled exception for %s %s: %s",
        request.method,
        request.url.path,
        exc,
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
