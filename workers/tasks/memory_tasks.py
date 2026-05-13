import asyncio
import logging

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# Compress a conversation buffer once it reaches this many messages.
COMPRESSION_THRESHOLD = 12


@celery_app.task
def compress_stale_sessions_all_users() -> None:
    """Every 6 hours: compress long conversation buffers for all active users."""

    async def _run() -> None:
        from shared.db.repositories import user_repo
        from shared.db.session import AsyncSessionLocal
        from services.memory.working_memory import conversation_buffer

        async with AsyncSessionLocal() as db:
            users = await user_repo.get_active_users(db)

        for user in users:
            try:
                phone = user.wa_phone_number
                count = await conversation_buffer.get_message_count(phone)
                if count >= COMPRESSION_THRESHOLD:
                    logger.info(
                        "Compressing session for user %s (%d messages)", user.id, count
                    )
                    from agents.memory_agent.compression import compress_session

                    await compress_session(str(user.id), phone)
            except Exception as exc:
                logger.error(
                    "Session compression failed for user %s: %s", user.id, exc
                )

    asyncio.run(_run())


@celery_app.task
def compress_user_session(user_id: str, phone: str) -> None:
    """Compress a single user's conversation buffer on demand."""

    async def _compress() -> None:
        from agents.memory_agent.compression import compress_session

        try:
            await compress_session(user_id, phone)
            logger.info("On-demand session compression complete for user %s", user_id)
        except Exception as exc:
            logger.error(
                "On-demand session compression failed for user %s: %s", user_id, exc
            )

    asyncio.run(_compress())


@celery_app.task
def consolidate_user_memories(user_id: str) -> None:
    """Consolidate semantic memories for a user (runs after significant events)."""

    async def _consolidate() -> None:
        try:
            from services.memory.user_memory import user_memory_service

            await user_memory_service.consolidate(user_id)
            logger.info("Memory consolidation complete for user %s", user_id)
        except Exception as exc:
            logger.error(
                "Memory consolidation failed for user %s: %s", user_id, exc
            )

    asyncio.run(_consolidate())
