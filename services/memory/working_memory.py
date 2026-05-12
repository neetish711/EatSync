import json
import logging

import redis.asyncio as aioredis

from shared.config import settings

logger = logging.getLogger(__name__)


class ConversationBuffer:
    """Redis-backed sliding-window conversation history for WhatsApp sessions.

    Stores up to MAX_TURNS complete exchange pairs (user + assistant) in a
    Redis list. The list is automatically trimmed to 2 * MAX_TURNS entries so
    memory consumption is bounded.

    FSM state (current onboarding step, active agent, etc.) is stored
    separately as a JSON blob under a different key with a longer TTL.
    """

    MAX_TURNS: int = 8
    TTL_SECONDS: int = 1800       # 30 minutes of inactivity resets context
    FSM_TTL_SECONDS: int = 3600   # FSM state persists for 1 hour

    def __init__(self) -> None:
        self.redis: aioredis.Redis = aioredis.from_url(
            settings.redis_url,
            decode_responses=True,
            encoding="utf-8",
        )

    def _key(self, phone: str) -> str:
        return f"wa_session:{phone}"

    def _fsm_key(self, phone: str) -> str:
        return f"wa_fsm:{phone}"

    async def add_message(self, phone: str, role: str, content: str) -> None:
        """Append a message to the conversation history and refresh the TTL.

        The list is trimmed to the last MAX_TURNS * 2 entries (each turn
        contains one user message and one assistant message).
        """
        key = self._key(phone)
        entry = json.dumps({"role": role, "content": content})
        async with self.redis.pipeline(transaction=True) as pipe:
            pipe.rpush(key, entry)
            pipe.ltrim(key, -(self.MAX_TURNS * 2), -1)
            pipe.expire(key, self.TTL_SECONDS)
            await pipe.execute()

    async def get_messages(self, phone: str) -> list[dict]:
        """Return the full conversation history as a list of role/content dicts."""
        key = self._key(phone)
        raw: list[str] = await self.redis.lrange(key, 0, -1)
        messages = []
        for entry in raw:
            try:
                messages.append(json.loads(entry))
            except json.JSONDecodeError:
                logger.warning("Skipping malformed conversation entry for %s", phone)
        return messages

    async def clear(self, phone: str) -> None:
        """Delete the conversation history for this phone number."""
        await self.redis.delete(self._key(phone))

    async def get_message_count(self, phone: str) -> int:
        """Return the number of individual messages (not turns) in the buffer."""
        return await self.redis.llen(self._key(phone))

    async def set_fsm_state(self, phone: str, state: dict) -> None:
        """Persist the FSM state dict for this phone number.

        Typical keys in state:
            agent      — which LangGraph agent is currently active
            step       — onboarding step index
            context    — any ephemeral data the agent needs across turns
        """
        await self.redis.set(
            self._fsm_key(phone),
            json.dumps(state),
            ex=self.FSM_TTL_SECONDS,
        )

    async def get_fsm_state(self, phone: str) -> dict | None:
        """Retrieve the FSM state dict, or None if it has expired or never existed."""
        raw = await self.redis.get(self._fsm_key(phone))
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Malformed FSM state for %s — clearing", phone)
            await self.clear_fsm_state(phone)
            return None

    async def clear_fsm_state(self, phone: str) -> None:
        """Delete the FSM state for this phone number."""
        await self.redis.delete(self._fsm_key(phone))

    async def set_context_value(self, phone: str, key: str, value: str) -> None:
        """Store a single ephemeral context key-value pair (TTL = FSM_TTL_SECONDS)."""
        redis_key = f"wa_ctx:{phone}:{key}"
        await self.redis.set(redis_key, value, ex=self.FSM_TTL_SECONDS)

    async def get_context_value(self, phone: str, key: str) -> str | None:
        """Retrieve a single ephemeral context value by key."""
        redis_key = f"wa_ctx:{phone}:{key}"
        return await self.redis.get(redis_key)

    async def clear_all(self, phone: str) -> None:
        """Remove conversation history AND FSM state for this phone number.

        Used when a user resets their session or completes onboarding.
        """
        await self.redis.delete(self._key(phone), self._fsm_key(phone))


conversation_buffer = ConversationBuffer()
