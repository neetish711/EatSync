import logging
from datetime import datetime, timedelta

from langchain_google_genai import ChatGoogleGenerativeAI

from shared.config import settings
from shared.db.session import AsyncSessionLocal
from shared.db.orm_models import ConversationSessionORM, UserORM
from services.memory.working_memory import conversation_buffer
from services.memory.user_memory import user_memory_service
from sqlalchemy import select, update

logger = logging.getLogger(__name__)

_llm = ChatGoogleGenerativeAI(
    model=settings.gemini_model,
    google_api_key=settings.google_api_key,
    temperature=0.1,
)

COMPRESSION_PROMPT = """Summarize this conversation in 2-3 sentences, extracting:
1. Key facts about the user (diet, goals, preferences, health info)
2. What was accomplished (meals logged, reminders set, etc.)
3. Any follow-up actions needed

Conversation:
{conversation}

Summary (be concise, factual, third-person):"""


async def compress_session(phone: str, user_id: str) -> str | None:
    """Compress a working memory session into a summary, extract facts to Mem0."""
    messages = await conversation_buffer.get_messages(phone)
    if len(messages) < 4:
        return None

    convo_text = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in messages
    )

    resp = await _llm.ainvoke([
        {"role": "user", "content": COMPRESSION_PROMPT.format(conversation=convo_text)},
    ])
    summary = resp.content.strip()

    # Store summary in DB
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(ConversationSessionORM)
            .where(ConversationSessionORM.user_id == user_id)
            .order_by(ConversationSessionORM.session_start.desc())
        )
        session = result.scalar_one_or_none()
        if session:
            await db.execute(
                update(ConversationSessionORM)
                .where(ConversationSessionORM.id == session.id)
                .values(context_summary=summary, session_end=datetime.utcnow())
            )
            await db.commit()

    # Extract facts and upsert to Mem0
    try:
        await user_memory_service.add_user_fact(
            user_id=user_id,
            fact=f"Session summary: {summary}",
            category="conversation",
        )
    except Exception as exc:
        logger.warning("Mem0 fact extraction failed: %s", exc)

    logger.info("Compressed session for user %s (%d messages)", user_id, len(messages))
    return summary


async def compress_stale_sessions() -> int:
    """Find sessions with >4 messages idle for >15 min and compress them."""
    cutoff = datetime.utcnow() - timedelta(minutes=15)
    compressed = 0

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(ConversationSessionORM, UserORM)
            .join(UserORM, ConversationSessionORM.user_id == UserORM.id)
            .where(
                ConversationSessionORM.session_end.is_(None),
                ConversationSessionORM.message_count > 4,
                ConversationSessionORM.session_start < cutoff,
            )
        )
        stale = result.all()

    for session_orm, user_orm in stale:
        try:
            summary = await compress_session(
                phone=user_orm.wa_phone_number,
                user_id=str(user_orm.id),
            )
            if summary:
                compressed += 1
        except Exception as exc:
            logger.error("Compression failed for session %s: %s", session_orm.id, exc)

    return compressed
