import asyncio
import logging
from dataclasses import dataclass, field

from services.memory.semantic_memory import semantic_memory
from services.memory.user_memory import user_memory_service
from services.memory.working_memory import conversation_buffer

logger = logging.getLogger(__name__)


@dataclass
class PromptContext:
    """All memory layers resolved and ready to be injected into an LLM prompt.

    Attributes:
        conversation_history: Recent turns from Redis working memory.
        user_profile:         Token-capped long-term profile string from Mem0.
        relevant_memories:    Top-K semantically similar meal summaries from Qdrant.
    """

    conversation_history: list[dict] = field(default_factory=list)
    user_profile: str = ""
    relevant_memories: list[str] = field(default_factory=list)

    def to_context_string(self) -> str:
        """Render the non-conversational context layers as a single prompt block.

        Returns an empty string if both profile and memories are empty so callers
        can do a simple truthiness check before appending to the prompt.
        """
        parts: list[str] = []
        if self.user_profile:
            parts.append(f"[User Profile]\n{self.user_profile}")
        valid_memories = [m for m in self.relevant_memories if m and m.strip()]
        if valid_memories:
            bullet_list = "\n".join(f"- {m}" for m in valid_memories)
            parts.append(f"[Relevant History]\n{bullet_list}")
        return "\n\n".join(parts)

    @property
    def estimated_tokens(self) -> int:
        """Rough token count across all context layers using tiktoken.

        Used by the agent to decide whether to truncate conversation history
        before building the final prompt.
        """
        from shared.utils.token_counter import count_tokens

        total = count_tokens(self.user_profile)
        total += sum(count_tokens(m) for m in self.relevant_memories if m)
        total += sum(
            count_tokens(msg.get("content", ""))
            for msg in self.conversation_history
        )
        return total


class MemoryManager:
    """Unified facade that reads all memory layers in parallel.

    The three memory stores (Redis working memory, Mem0 long-term memory,
    Qdrant semantic memory) are queried concurrently with ``asyncio.gather``.
    Any individual store failure is caught and replaced with a safe default
    so the agent always receives a valid PromptContext.
    """

    async def get_prompt_context(
        self,
        user_id: str,
        phone: str,
        current_query: str,
    ) -> PromptContext:
        """Fetch all context layers in parallel and return a PromptContext.

        Args:
            user_id:       Internal UUID string of the user (for Mem0 + Qdrant).
            phone:         E.164 phone number (for Redis key lookup).
            current_query: The user's latest message, used to drive semantic search.
        """
        results = await asyncio.gather(
            conversation_buffer.get_messages(phone),
            user_memory_service.get_user_context(user_id, current_query),
            semantic_memory.retrieve_relevant_meals(user_id, current_query, top_k=3),
            return_exceptions=True,
        )

        conversation_history, user_profile, semantic_hits = results

        if isinstance(conversation_history, BaseException):
            logger.warning("Working memory read failed: %s", conversation_history)
            conversation_history = []

        if isinstance(user_profile, BaseException):
            logger.warning("Mem0 read failed: %s", user_profile)
            user_profile = ""

        if isinstance(semantic_hits, BaseException):
            logger.warning("Qdrant semantic read failed: %s", semantic_hits)
            semantic_hits = []

        return PromptContext(
            conversation_history=conversation_history,
            user_profile=user_profile,
            relevant_memories=semantic_hits,
        )

    async def save_exchange(
        self,
        phone: str,
        user_message: str,
        assistant_response: str,
    ) -> None:
        """Persist a completed user–assistant exchange to working memory.

        Both messages are written concurrently. Failures are logged but not
        re-raised so a Redis write failure never breaks the response flow.
        """
        try:
            await asyncio.gather(
                conversation_buffer.add_message(phone, "user", user_message),
                conversation_buffer.add_message(phone, "assistant", assistant_response),
            )
        except Exception as exc:
            logger.warning("save_exchange failed for phone=%s: %s", phone, exc)

    async def save_user_insight(
        self,
        user_id: str,
        insight: str,
        category: str = "general",
    ) -> None:
        """Store a distilled insight about a user in Mem0 long-term memory.

        Called by agents after detecting notable facts (e.g. "user consistently
        skips breakfast on weekdays", "user prefers South Indian food").
        """
        await user_memory_service.add_user_fact(user_id, insight, category=category)

    async def store_meal_semantic(
        self,
        user_id: str,
        meal_date: str,
        meal_type: str,
        food_summary: str,
        adherence_impact: float = 0.0,
    ) -> None:
        """Write a meal entry to Qdrant for future semantic retrieval."""
        await semantic_memory.store_meal_log(
            user_id=user_id,
            meal_date=meal_date,
            meal_type=meal_type,
            food_summary=food_summary,
            adherence_impact=adherence_impact,
        )

    async def store_adherence_semantic(
        self,
        user_id: str,
        event_date: str,
        event_type: str,
        adherence_score: float,
        context: str,
    ) -> None:
        """Write an adherence event to Qdrant for future semantic retrieval."""
        await semantic_memory.store_adherence_event(
            user_id=user_id,
            event_date=event_date,
            event_type=event_type,
            adherence_score=adherence_score,
            context=context,
        )

    async def clear_session(self, phone: str) -> None:
        """Clear Redis working memory and FSM state for the given phone number.

        Does NOT touch Mem0 or Qdrant — long-term memory is preserved.
        """
        await conversation_buffer.clear_all(phone)

    async def delete_all_user_data(self, user_id: str, phone: str) -> None:
        """GDPR-compliant full erasure: clear all three memory stores.

        Call on account deletion requests.
        """
        await asyncio.gather(
            conversation_buffer.clear_all(phone),
            user_memory_service.delete_user_memory(user_id),
            semantic_memory.delete_user_data(user_id),
            return_exceptions=True,
        )
        logger.info("All memory erased for user=%s phone=%s", user_id, phone)


memory_manager = MemoryManager()
