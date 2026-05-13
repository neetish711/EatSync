import uuid
import logging

from agents.base import BaseAgent
from agents.grocery.tools import generate_grocery_cart, format_cart_for_whatsapp
from agents.grocery.prompts import CART_APPROVAL_MESSAGE
from shared.db.session import AsyncSessionLocal
import shared.db.repositories.grocery_repo as grocery_repo

logger = logging.getLogger(__name__)


class GroceryAgent(BaseAgent):

    async def handle(self, message: dict, user) -> str:
        text = (message.get("text") or "").strip().lower()
        uid = uuid.UUID(str(user.id))

        async with AsyncSessionLocal() as db:
            pending_cart = await grocery_repo.get_pending_cart(db, uid)

        if pending_cart and any(w in text for w in ["approve", "yes", "ok", "confirm", "order"]):
            return await self._approve_cart(uid, pending_cart.id)

        if pending_cart and any(w in text for w in ["reject", "no", "cancel", "change"]):
            return await self._reject_cart(uid, pending_cart.id)

        if pending_cart:
            cart_text = format_cart_for_whatsapp(pending_cart)
            return f"You have a pending cart:\n\n{cart_text}\n\nReply *approve* to order or *reject* to cancel."

        return await self._generate_and_send_cart(user)

    async def generate_cart_for_user(self, user) -> None:
        """Called by Celery weekly task."""
        await self._generate_and_send_cart(user)

    async def _generate_and_send_cart(self, user) -> str:
        uid = uuid.UUID(str(user.id))
        try:
            cart_items = await generate_grocery_cart(uid)
        except Exception as exc:
            logger.error("Cart generation failed: %s", exc)
            return "I ran into an issue generating your grocery list. Try again shortly."

        async with AsyncSessionLocal() as db:
            from datetime import date, timedelta
            week_start = date.today() - timedelta(days=date.today().weekday())
            cart_orm = await grocery_repo.create_cart(db, uid, week_start, cart_items)
            await db.commit()
            cart_id = cart_orm.id

        async with AsyncSessionLocal() as db:
            cart = await grocery_repo.get_cart_by_id(db, cart_id)

        cart_text = format_cart_for_whatsapp(cart)
        phone = getattr(user, "wa_phone_number", "")
        if phone:
            await self.wa.send_buttons(
                phone,
                f"{CART_APPROVAL_MESSAGE}\n\n{cart_text}",
                buttons=[
                    {"id": "approve_cart", "title": "✅ Approve"},
                    {"id": "reject_cart", "title": "❌ Reject"},
                ],
            )
            return ""
        return f"{CART_APPROVAL_MESSAGE}\n\n{cart_text}\n\nReply *approve* or *reject*."

    async def _approve_cart(self, uid: uuid.UUID, cart_id: uuid.UUID) -> str:
        async with AsyncSessionLocal() as db:
            await grocery_repo.approve_cart(db, cart_id)
            await db.commit()

        # In production this triggers Instamart; for MVP we mock
        async with AsyncSessionLocal() as db:
            await grocery_repo.submit_cart(db, cart_id, instamart_order_id="MOCK-ORDER")
            await db.commit()

        return "✅ *Order placed!* Your groceries will be delivered. Track via Instamart app."

    async def _reject_cart(self, uid: uuid.UUID, cart_id: uuid.UUID) -> str:
        async with AsyncSessionLocal() as db:
            await grocery_repo.update_status(db, cart_id, "rejected")
            await db.commit()
        return "Cart rejected. Reply *'generate grocery list'* to create a new one anytime."


grocery_agent = GroceryAgent()
