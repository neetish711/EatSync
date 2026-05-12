import logging
import uuid

from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from shared.config import settings

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIM = 1536

COLLECTIONS = [
    "meal_logs_semantic",
    "adherence_events_semantic",
]


class SemanticMemoryService:
    """Qdrant-backed semantic memory for meal history and adherence pattern retrieval.

    Each user's meal logs and adherence events are embedded and stored in separate
    Qdrant collections. At query time the top-K most semantically similar entries
    for a given user are returned as plain strings for injection into the LLM prompt.

    All public methods are fully async and swallow exceptions so that a Qdrant outage
    never surfaces to the user — the agent falls back to running without semantic context.
    """

    def __init__(self) -> None:
        api_key: str | None = settings.qdrant_api_key or None
        self.client = AsyncQdrantClient(url=settings.qdrant_url, api_key=api_key)
        self.openai = AsyncOpenAI(api_key=settings.openai_api_key)

    async def ensure_collections(self) -> None:
        """Create Qdrant collections if they do not already exist.

        Call once on application startup (or lazily before the first write).
        Idempotent — safe to call multiple times.
        """
        for collection in COLLECTIONS:
            try:
                exists = await self.client.collection_exists(collection)
                if not exists:
                    await self.client.create_collection(
                        collection_name=collection,
                        vectors_config=VectorParams(
                            size=EMBEDDING_DIM,
                            distance=Distance.COSINE,
                        ),
                    )
                    logger.info("Created Qdrant collection '%s'", collection)
            except Exception as exc:
                logger.error(
                    "Failed to ensure Qdrant collection '%s': %s", collection, exc
                )

    async def _embed(self, text: str) -> list[float]:
        """Return an embedding vector for ``text`` using the OpenAI embeddings API."""
        response = await self.openai.embeddings.create(
            model=EMBEDDING_MODEL,
            input=text,
        )
        return response.data[0].embedding

    async def store_meal_log(
        self,
        user_id: str,
        meal_date: str,
        meal_type: str,
        food_summary: str,
        adherence_impact: float = 0.0,
    ) -> None:
        """Embed and store a meal log entry in the ``meal_logs_semantic`` collection.

        Args:
            user_id:         Internal UUID of the user (str).
            meal_date:       ISO date string e.g. "2025-05-12".
            meal_type:       One of breakfast | lunch | dinner | snack | ...
            food_summary:    Human-readable summary of the meal, e.g.
                             "2 rotis, dal tadka, 1 cup curd".
            adherence_impact: Float in [-1, 1] indicating whether this meal
                              helped (+) or hurt (-) adherence to the nutrition goal.
        """
        text = f"{meal_date} {meal_type}: {food_summary}"
        try:
            vector = await self._embed(text)
            await self.client.upsert(
                collection_name="meal_logs_semantic",
                points=[
                    PointStruct(
                        id=str(uuid.uuid4()),
                        vector=vector,
                        payload={
                            "user_id": user_id,
                            "meal_date": meal_date,
                            "meal_type": meal_type,
                            "food_summary": food_summary,
                            "adherence_impact": adherence_impact,
                        },
                    )
                ],
            )
        except Exception as exc:
            logger.warning("store_meal_log failed for user=%s: %s", user_id, exc)

    async def store_adherence_event(
        self,
        user_id: str,
        event_date: str,
        event_type: str,
        adherence_score: float,
        context: str,
    ) -> None:
        """Embed and store an adherence event in the ``adherence_events_semantic`` collection.

        Args:
            user_id:         Internal UUID of the user (str).
            event_date:      ISO date string.
            event_type:      E.g. "daily_summary", "missed_meal", "exceeded_calories".
            adherence_score: Float 0–100 representing the day's adherence percentage.
            context:         Free-text description of what happened, used for retrieval.
        """
        text = f"{event_date} {event_type}: score={adherence_score} {context}"
        try:
            vector = await self._embed(text)
            await self.client.upsert(
                collection_name="adherence_events_semantic",
                points=[
                    PointStruct(
                        id=str(uuid.uuid4()),
                        vector=vector,
                        payload={
                            "user_id": user_id,
                            "event_date": event_date,
                            "event_type": event_type,
                            "adherence_score": adherence_score,
                            "context": context,
                        },
                    )
                ],
            )
        except Exception as exc:
            logger.warning(
                "store_adherence_event failed for user=%s: %s", user_id, exc
            )

    async def retrieve_relevant_meals(
        self,
        user_id: str,
        query: str,
        top_k: int = 3,
    ) -> list[str]:
        """Return the ``top_k`` most semantically similar meal summaries for a user.

        Results are filtered to the requesting user and returned as plain strings
        so they can be directly appended to the prompt context.

        Returns an empty list on failure.
        """
        try:
            vector = await self._embed(query)
            results = await self.client.search(
                collection_name="meal_logs_semantic",
                query_vector=vector,
                query_filter=Filter(
                    must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
                ),
                limit=top_k,
            )
            return [r.payload.get("food_summary", "") for r in results if r.payload]
        except Exception as exc:
            logger.warning(
                "retrieve_relevant_meals failed for user=%s: %s", user_id, exc
            )
            return []

    async def retrieve_adherence_patterns(
        self,
        user_id: str,
        query: str,
        top_k: int = 3,
    ) -> list[str]:
        """Return the ``top_k`` most semantically similar adherence event contexts.

        Returns an empty list on failure.
        """
        try:
            vector = await self._embed(query)
            results = await self.client.search(
                collection_name="adherence_events_semantic",
                query_vector=vector,
                query_filter=Filter(
                    must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
                ),
                limit=top_k,
            )
            return [r.payload.get("context", "") for r in results if r.payload]
        except Exception as exc:
            logger.warning(
                "retrieve_adherence_patterns failed for user=%s: %s", user_id, exc
            )
            return []

    async def delete_user_data(self, user_id: str) -> None:
        """Delete all semantic memory points belonging to a user (GDPR / account deletion).

        Uses payload-filter delete — no point IDs required.
        """
        user_filter = Filter(
            must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
        )
        for collection in COLLECTIONS:
            try:
                await self.client.delete(
                    collection_name=collection,
                    points_selector=user_filter,
                )
                logger.info(
                    "Deleted semantic memory from '%s' for user=%s", collection, user_id
                )
            except Exception as exc:
                logger.error(
                    "Failed to delete semantic memory from '%s' for user=%s: %s",
                    collection,
                    user_id,
                    exc,
                )


semantic_memory = SemanticMemoryService()
