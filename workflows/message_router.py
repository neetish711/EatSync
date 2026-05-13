"""
Root message router: classifies intent and dispatches to the correct agent.
Called by the WhatsApp webhook BackgroundTask.
"""
import logging
import uuid

from langchain_google_genai import ChatGoogleGenerativeAI

from shared.config import settings
from shared.db.session import AsyncSessionLocal
from shared.db.orm_models import UserORM, UserPreferencesORM
from shared.utils.whatsapp_formatter import wa_sender
from services.memory.working_memory import conversation_buffer
import shared.db.repositories.user_repo as user_repo

logger = logging.getLogger(__name__)

_llm = ChatGoogleGenerativeAI(
    model=settings.gemini_model,
    google_api_key=settings.google_api_key,
    temperature=0.0,
)

INTENT_PROMPT = """Classify this WhatsApp message into exactly one intent.

Message: {message}

Intents:
- log_meal: logging food eaten (e.g. "had dosa for breakfast", "just ate rice and dal")
- meal_question: asking about nutrition, calories, what to eat
- grocery: anything about groceries, shopping list, weekly cart
- reminder: setting/cancelling/listing reminders
- progress: asking about adherence, streak, weekly report, progress
- general: anything else

Reply with exactly one word (the intent name):"""


async def route_message(inbound: dict) -> None:
    """Main entry point called by BackgroundTask."""
    phone = inbound.get("phone", "")
    text = inbound.get("text", "") or ""
    message_type = inbound.get("type", "text")

    if not phone:
        logger.error("route_message: missing phone number")
        return

    # 1. Resolve or create user
    user = await _resolve_user(phone)
    if not user:
        logger.error("route_message: failed to resolve user for %s", phone)
        return

    # 2. Save inbound message to working memory
    await conversation_buffer.add_message(phone, "user", text)

    # 3. Check onboarding status
    if user.onboarding_status != "completed":
        response = await _handle_onboarding(text, user, inbound)
        if response:
            await wa_sender.send_text(phone, response)
            await conversation_buffer.add_message(phone, "assistant", response)
        return

    # 4. Check for active FSM state (e.g. mid cart approval)
    fsm_state = await conversation_buffer.get_fsm_state(phone)
    if fsm_state:
        response = await _resume_fsm(fsm_state, inbound, user)
        if response:
            await wa_sender.send_text(phone, response)
            await conversation_buffer.add_message(phone, "assistant", response)
        return

    # 5. Classify intent
    intent = await _classify_intent(text)
    logger.info("Routing phone=%s intent=%s", phone, intent)

    # 6. Dispatch
    response = await _dispatch(intent, inbound, user)
    if response:
        await wa_sender.send_text(phone, response)
        await conversation_buffer.add_message(phone, "assistant", response)


async def _resolve_user(phone: str):
    async with AsyncSessionLocal() as db:
        user = await user_repo.get_by_phone(db, phone)
        if not user:
            user = await user_repo.create(db, phone)
            await db.commit()
            # Re-fetch to get all attrs
            user = await user_repo.get_by_phone(db, phone)
    return user


async def _handle_onboarding(text: str, user, inbound: dict) -> str:
    from agents.onboarding.agent import OnboardingAgent
    agent = OnboardingAgent()
    return await agent.handle(inbound, user)


async def _resume_fsm(fsm_state: str, inbound: dict, user) -> str:
    """Resume an in-progress multi-step FSM (e.g. cart approval)."""
    if fsm_state.startswith("grocery"):
        from agents.grocery.agent import grocery_agent
        return await grocery_agent.handle(inbound, user)
    return ""


async def _classify_intent(text: str) -> str:
    if not text.strip():
        return "general"
    try:
        resp = await _llm.ainvoke([
            {"role": "user", "content": INTENT_PROMPT.format(message=text)},
        ])
        intent = resp.content.strip().lower().replace(".", "").split()[0]
        valid = {"log_meal", "meal_question", "grocery", "reminder", "progress", "general"}
        return intent if intent in valid else "general"
    except Exception as exc:
        logger.warning("Intent classification failed: %s", exc)
        return "general"


async def _dispatch(intent: str, inbound: dict, user) -> str:
    if intent in ("log_meal", "meal_question"):
        from agents.nutrition.agent import nutrition_agent
        return await nutrition_agent.handle(inbound, user)

    if intent == "grocery":
        from agents.grocery.agent import grocery_agent
        return await grocery_agent.handle(inbound, user)

    if intent == "reminder":
        from agents.reminder.agent import reminder_agent
        return await reminder_agent.handle(inbound, user)

    if intent == "progress":
        from agents.accountability.agent import accountability_agent
        return await accountability_agent.handle(inbound, user)

    # Fallback: nutrition handles general food queries
    from agents.nutrition.agent import nutrition_agent
    return await nutrition_agent.handle(inbound, user)
