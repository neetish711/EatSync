import logging
from typing import Any

from shared.config import settings
from shared.utils.token_counter import count_tokens, truncate_to_token_limit

logger = logging.getLogger(__name__)

MAX_PROFILE_TOKENS = 500


def _build_mem0_config() -> dict:
    """Construct the Mem0 configuration dict from application settings."""
    qdrant_host_port = settings.qdrant_url.replace("http://", "").replace("https://", "")
    if ":" in qdrant_host_port:
        qdrant_host, qdrant_port_str = qdrant_host_port.rsplit(":", 1)
        qdrant_port = int(qdrant_port_str) if qdrant_port_str.isdigit() else 6333
    else:
        qdrant_host = qdrant_host_port
        qdrant_port = 6333

    return {
        "llm": {
            "provider": "openai",
            "config": {
                "model": settings.openai_model,
                "api_key": settings.openai_api_key,
            },
        },
        "embedder": {
            "provider": "openai",
            "config": {
                "model": "text-embedding-3-small",
                "api_key": settings.openai_api_key,
            },
        },
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "host": qdrant_host,
                "port": qdrant_port,
                "collection_name": "mem0_user_memory",
            },
        },
    }


class UserMemoryService:
    """Thin async wrapper around the Mem0 Memory client.

    Mem0's Python client is synchronous; all calls are wrapped in logging
    and broad exception handlers so that a Mem0 or embedding API outage never
    surfaces to the user — the agent simply runs without long-term memory context.
    """

    def __init__(self) -> None:
        from mem0 import Memory

        self.client: Memory = Memory.from_config(_build_mem0_config())

    async def get_user_context(
        self,
        user_id: str,
        query: str = "user profile preferences goals schedule",
    ) -> str:
        """Return a compressed, token-limited string of the user's long-term memory.

        Searches Mem0 for the top-15 memories most semantically relevant to
        ``query``, joins them with " | " separators, and truncates to
        MAX_PROFILE_TOKENS before returning.

        Returns an empty string on any failure so callers never receive None.
        """
        try:
            result: Any = self.client.search(query=query, user_id=user_id, limit=15)
            memories: list = result.get("results", []) if isinstance(result, dict) else result
            parts: list[str] = []
            for mem in memories:
                text = mem.get("memory", "") if isinstance(mem, dict) else str(mem)
                if text:
                    parts.append(text)
            context = " | ".join(parts)
            return truncate_to_token_limit(context, MAX_PROFILE_TOKENS)
        except Exception as exc:
            logger.warning("get_user_context failed for user=%s: %s", user_id, exc)
            return ""

    async def add_user_fact(
        self,
        user_id: str,
        fact: str,
        category: str = "general",
    ) -> None:
        """Store a free-text fact about a user in Mem0.

        Mem0 handles deduplication and merging of conflicting facts internally.
        Failures are silently swallowed — this is a best-effort background write.
        """
        try:
            self.client.add(
                messages=[{"role": "user", "content": fact}],
                user_id=user_id,
                metadata={"category": category},
            )
        except Exception as exc:
            logger.warning("add_user_fact failed for user=%s: %s", user_id, exc)

    async def update_full_profile(self, user_id: str, profile_data: dict) -> None:
        """Format a structured profile dict into a human-readable string and store it.

        Called after onboarding completion or when the user updates their profile
        via the dashboard. The formatted string is designed to fit comfortably
        within the MAX_PROFILE_TOKENS budget when later retrieved.
        """
        profile_text = _format_profile_for_memory(profile_data)
        await self.add_user_fact(user_id, profile_text, category="profile")

    async def get_recent_facts(self, user_id: str, category: str, limit: int = 5) -> list[str]:
        """Return recent memories for a user filtered by category metadata.

        Useful for fetching specific slices of memory (e.g. only 'dietary' facts).
        """
        try:
            result: Any = self.client.search(
                query=category,
                user_id=user_id,
                limit=limit,
                filters={"category": category},
            )
            memories: list = result.get("results", []) if isinstance(result, dict) else result
            return [
                mem.get("memory", "") if isinstance(mem, dict) else str(mem)
                for mem in memories
            ]
        except Exception as exc:
            logger.warning(
                "get_recent_facts(category=%s) failed for user=%s: %s",
                category,
                user_id,
                exc,
            )
            return []

    async def delete_user_memory(self, user_id: str) -> None:
        """Hard-delete all Mem0 memories for a user (GDPR / account deletion)."""
        try:
            self.client.delete_all(user_id=user_id)
            logger.info("Mem0 memories deleted for user=%s", user_id)
        except Exception as exc:
            logger.error("delete_user_memory failed for user=%s: %s", user_id, exc)


def _format_profile_for_memory(data: dict) -> str:
    """Render a profile dict as a pipe-separated human-readable string.

    Keeps the string short so it fits within the per-user token budget
    when retrieved and injected into prompt context.
    """
    parts: list[str] = []
    if data.get("name"):
        parts.append(f"Name: {data['name']}")
    if data.get("age"):
        parts.append(f"Age: {data['age']}")
    if data.get("gender"):
        parts.append(f"Gender: {data['gender']}")
    if data.get("city"):
        parts.append(f"City: {data['city']}")
    if data.get("diet_type"):
        parts.append(f"Diet: {data['diet_type']}")
    if data.get("health_goals"):
        goals = data["health_goals"]
        goals_str = ", ".join(goals) if isinstance(goals, list) else str(goals)
        parts.append(f"Goals: {goals_str}")
    if data.get("calories_target"):
        parts.append(f"Calories: {data['calories_target']}kcal")
    if data.get("protein_g"):
        parts.append(f"Protein: {data['protein_g']}g")
    if data.get("height_cm"):
        parts.append(f"Height: {data['height_cm']}cm")
    if data.get("weight_kg"):
        parts.append(f"Weight: {data['weight_kg']}kg")
    if data.get("activity_level"):
        parts.append(f"Activity: {data['activity_level']}")
    if data.get("allergies"):
        allergies = data["allergies"]
        parts.append(f"Allergies: {', '.join(allergies) if isinstance(allergies, list) else allergies}")
    if data.get("disliked_foods"):
        dislikes = data["disliked_foods"]
        parts.append(f"Dislikes: {', '.join(dislikes) if isinstance(dislikes, list) else dislikes}")
    if data.get("cuisine_preferences"):
        cuisines = data["cuisine_preferences"]
        parts.append(f"Cuisines: {', '.join(cuisines) if isinstance(cuisines, list) else cuisines}")
    if data.get("medical_conditions"):
        conditions = data["medical_conditions"]
        parts.append(
            f"Medical: {', '.join(conditions) if isinstance(conditions, list) else conditions}"
        )
    return " | ".join(parts)


user_memory_service = UserMemoryService()
