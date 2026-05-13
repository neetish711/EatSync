import asyncio
import logging
from datetime import date, timedelta

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# Maximum voice escalation calls per user per week
MAX_CALLS_PER_WEEK = 2
# Only call during these hours (IST)
CALL_HOUR_START = 9
CALL_HOUR_END = 20


@celery_app.task
def trigger_escalation_call(user_id: str, phone: str, user_name: str) -> None:
    """Trigger a voice escalation call when WhatsApp nudges have been ignored."""

    async def _trigger() -> None:
        import uuid

        from sqlalchemy import select, text

        from shared.db.session import AsyncSessionLocal
        from shared.utils.time_utils import get_ist_hour

        hour = get_ist_hour()
        if not (CALL_HOUR_START <= hour <= CALL_HOUR_END):
            logger.info(
                "Skipping voice call for user %s — outside calling hours (IST %d)",
                user_id,
                hour,
            )
            return

        # Rate-limit: max 2 calls per calendar week
        async with AsyncSessionLocal() as db:
            week_start = date.today() - timedelta(days=date.today().weekday())
            result = await db.execute(
                text(
                    "SELECT COUNT(*) FROM accountability_records "
                    "WHERE user_id = :uid "
                    "AND record_date >= :ws "
                    "AND voice_call_triggered = TRUE"
                ),
                {"uid": str(uuid.UUID(user_id)), "ws": str(week_start)},
            )
            call_count = result.scalar() or 0

        if call_count >= MAX_CALLS_PER_WEEK:
            logger.info(
                "Skipping voice call for user %s — weekly limit reached (%d)",
                user_id,
                call_count,
            )
            return

        # Compute recent streak for personalised script
        import uuid as _uuid

        from shared.db.repositories import accountability_repo
        from shared.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            records = await accountability_repo.get_recent_records(
                db, _uuid.UUID(user_id), days=7
            )
        scores = [float(r.adherence_score or 0) for r in records]
        streak = sum(1 for s in scores if s >= 50)

        from agents.voice.agent import voice_agent

        await voice_agent.escalate(user_id, phone, user_name, streak)

        # Mark the call in today's accountability record
        async with AsyncSessionLocal() as db:
            await accountability_repo.mark_voice_call_triggered(
                db, _uuid.UUID(user_id), date.today()
            )
            await db.commit()

        logger.info(
            "Voice escalation call triggered for user %s (streak=%d)", user_id, streak
        )

    asyncio.run(_trigger())


@celery_app.task
def schedule_followup_call(user_id: str, phone: str, user_name: str, delay_hours: int = 24) -> None:
    """Schedule a follow-up voice call after an initial escalation."""
    trigger_escalation_call.apply_async(
        args=[user_id, phone, user_name],
        countdown=delay_hours * 3600,
    )
    logger.info(
        "Follow-up voice call scheduled for user %s in %d hours",
        user_id,
        delay_hours,
    )
