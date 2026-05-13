import asyncio
import logging
from datetime import date, timedelta

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task
def send_weekly_grocery_prompt_all_users() -> None:
    """Sunday morning: prompt all active users to generate their weekly grocery list."""

    async def _run() -> None:
        from shared.db.repositories import user_repo
        from shared.db.session import AsyncSessionLocal
        from shared.utils.whatsapp_formatter import wa_sender

        async with AsyncSessionLocal() as db:
            users = await user_repo.get_active_users(db)

        for user in users:
            if user.onboarding_status and user.onboarding_status.value == "completed":
                try:
                    name = user.display_name or "there"
                    await wa_sender.send_buttons(
                        user.wa_phone_number,
                        (
                            f"🛒 Good morning, {name}! Ready to set up this week's groceries?\n"
                            f"I'll generate your personalised list in seconds based on your goals!"
                        ),
                        [{"id": "generate_grocery", "title": "📋 Generate List"}],
                    )
                    logger.info("Grocery prompt sent to user %s", user.id)
                except Exception as exc:
                    logger.error(
                        "Grocery prompt failed for user %s: %s", user.id, exc
                    )

    asyncio.run(_run())


@celery_app.task
def expire_stale_carts() -> None:
    """Nightly at 2 AM: cancel draft/pending carts older than 7 days."""

    async def _run() -> None:
        from sqlalchemy import text

        from shared.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            cutoff = date.today() - timedelta(days=7)
            result = await db.execute(
                text(
                    "UPDATE grocery_carts "
                    "SET status = 'cancelled', updated_at = NOW() "
                    "WHERE status IN ('draft', 'pending') "
                    "AND week_start_date < :cutoff"
                ),
                {"cutoff": str(cutoff)},
            )
            await db.commit()
            logger.info(
                "Expired stale grocery carts older than %s (rows affected: %s)",
                cutoff,
                result.rowcount,
            )

    asyncio.run(_run())


@celery_app.task
def generate_grocery_list_for_user(user_id: str, cart_id: str) -> None:
    """Trigger the GroceryAgent to populate a specific cart (called from API layer)."""

    async def _generate() -> None:
        try:
            from workflows.grocery_agent import run_grocery_agent

            await run_grocery_agent(user_id=user_id, cart_id=cart_id)
            logger.info(
                "Grocery list generation complete: user=%s cart=%s", user_id, cart_id
            )
        except Exception as exc:
            logger.error(
                "Grocery list generation failed: user=%s cart=%s error=%s",
                user_id,
                cart_id,
                exc,
            )

    asyncio.run(_generate())
