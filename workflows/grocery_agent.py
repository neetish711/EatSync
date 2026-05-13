"""
Grocery agent workflow entry point.
Called by grocery Celery tasks and the groceries router.
"""
import uuid
import logging

logger = logging.getLogger(__name__)


async def run_grocery_agent(user_id: str, cart_id: str | None = None) -> None:
    """Generate a grocery cart for a user and send WhatsApp approval request."""
    from shared.db.session import AsyncSessionLocal
    from shared.db.orm_models import UserORM
    from agents.grocery.agent import grocery_agent

    async with AsyncSessionLocal() as db:
        user = await db.get(UserORM, uuid.UUID(user_id))

    if not user:
        logger.error("run_grocery_agent: user %s not found", user_id)
        return

    await grocery_agent.generate_cart_for_user(user)
