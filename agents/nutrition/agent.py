import re
import uuid
import logging
from datetime import date

from agents.base import BaseAgent
from agents.nutrition.tools import parse_meal_from_text, calculate_nutrition_goals
from agents.nutrition.prompts import (
    NUTRITION_SYSTEM_PROMPT,
    MEAL_SUGGESTION_PROMPT,
    DAILY_SUMMARY_PROMPT,
)
from shared.db.session import AsyncSessionLocal
from shared.models.meal import MealLogCreate, MealType, FoodItem
import shared.db.repositories.meal_repo as meal_repo
from services.memory.semantic_memory import semantic_memory

logger = logging.getLogger(__name__)

_MEAL_TYPE_MAP = {
    "breakfast": MealType.BREAKFAST,
    "mid_morning_snack": MealType.MID_MORNING_SNACK,
    "lunch": MealType.LUNCH,
    "evening_snack": MealType.EVENING_SNACK,
    "dinner": MealType.DINNER,
}


class NutritionAgent(BaseAgent):
    async def handle(self, message: dict, user) -> str:
        phone = message["from_number"]
        text = (message.get("text") or "").strip()

        intent = self._classify_intent(text)
        ctx = await self.memory.get_prompt_context(str(user.id), phone, text)

        if intent == "log_meal":
            return await self._log_meal(text, phone, user, ctx)
        elif intent == "suggest_meal":
            return await self._suggest_meal(text, phone, user, ctx)
        elif intent == "summary":
            return await self._daily_summary(phone, user)
        else:
            return await self._answer_nutrition_question(text, phone, user, ctx)

    # ── Intent classification ────────────────────────────────────────────────

    def _classify_intent(self, text: str) -> str:
        text_lower = text.lower()
        log_keywords = [
            "log ", "had ", "ate ", "eaten", "just had",
            "breakfast:", "lunch:", "dinner:", "snack:",
        ]
        suggest_keywords = ["suggest", "what to eat", "recommend", "what should i", "meal idea"]
        summary_keywords = [
            "summary", "how did i do", "today's intake",
            "progress today", "calories today",
        ]

        if any(kw in text_lower for kw in log_keywords):
            return "log_meal"
        elif any(kw in text_lower for kw in suggest_keywords):
            return "suggest_meal"
        elif any(kw in text_lower for kw in summary_keywords):
            return "summary"
        return "question"

    # ── Meal type detection ──────────────────────────────────────────────────

    def _detect_meal_type(self, text: str) -> str:
        from shared.utils.time_utils import get_ist_hour

        text_lower = text.lower()
        if "breakfast" in text_lower:
            return "breakfast"
        if "lunch" in text_lower:
            return "lunch"
        if "dinner" in text_lower:
            return "dinner"
        if "snack" in text_lower or "evening" in text_lower:
            return "evening_snack"
        # Infer from IST hour
        hour = get_ist_hour()
        if hour < 10:
            return "breakfast"
        elif hour < 14:
            return "lunch"
        elif hour < 17:
            return "evening_snack"
        return "dinner"

    # ── Diet type extraction from Mem0 context ───────────────────────────────

    def _get_diet_type(self, user_profile_str: str) -> str:
        profile_lower = user_profile_str.lower()
        if "non_veg" in profile_lower or "non-veg" in profile_lower or "non_vegetarian" in profile_lower:
            return "non_vegetarian"
        elif "vegan" in profile_lower:
            return "vegan"
        elif "jain" in profile_lower:
            return "jain"
        elif "eggetarian" in profile_lower:
            return "eggetarian"
        return "vegetarian"

    # ── Log meal ─────────────────────────────────────────────────────────────

    async def _log_meal(self, text: str, phone: str, user, ctx) -> str:
        diet_type = self._get_diet_type(ctx.user_profile)

        # Strip leading "log lunch: ..." -> "..."
        clean_text = re.sub(
            r"^(log\s+)?(breakfast|lunch|dinner|snack|evening snack)[:\s]+",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()
        if not clean_text:
            clean_text = text

        food_items = await parse_meal_from_text(clean_text, diet_type, self.llm_structured)

        if not food_items:
            return (
                "I couldn't parse that meal. Try: 'log lunch: dal rice and sabzi' 🍱"
            )

        meal_type_str = self._detect_meal_type(text)
        meal_type_enum = _MEAL_TYPE_MAP.get(meal_type_str, MealType.LUNCH)

        meal_create = MealLogCreate(
            meal_type=meal_type_enum,
            food_items=food_items,
            meal_date=date.today(),
            source="whatsapp",
        )

        async with AsyncSessionLocal() as db:
            log = await meal_repo.create_meal_log(db, uuid.UUID(str(user.id)), meal_create)
            await db.commit()

        # Store in semantic memory (best-effort)
        food_summary = ", ".join(
            f"{fi.name} ({fi.quantity_g:.0f}g)" for fi in food_items
        )
        try:
            await semantic_memory.store_meal_log(
                user_id=str(user.id),
                meal_date=str(date.today()),
                meal_type=meal_type_str,
                food_summary=food_summary,
            )
        except Exception as exc:
            logger.warning("Semantic meal store failed: %s", exc)

        cal = round(log.total_calories or 0)
        prot = round(log.total_protein_g or 0, 1)
        return (
            f"✅ Logged {meal_type_str.replace('_', ' ').title()}!\n"
            f"📊 {cal} kcal | {prot}g protein\n"
            f"Foods: {food_summary}\n\n"
            f"Reply *'summary'* to see today's progress 📈"
        )

    # ── Suggest meal ─────────────────────────────────────────────────────────

    async def _suggest_meal(self, text: str, phone: str, user, ctx) -> str:
        meal_type = self._detect_meal_type(text)
        diet_type = self._get_diet_type(ctx.user_profile)

        prompt = MEAL_SUGGESTION_PROMPT.format(
            meal_type=meal_type,
            diet_type=diet_type,
            calories_remaining=600,
            protein_remaining=30,
            user_context=(ctx.user_profile or "")[:200],
        )
        resp = await self.llm_fast.ainvoke(
            [
                {"role": "system", "content": NUTRITION_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ]
        )
        return resp.content

    # ── Daily summary ─────────────────────────────────────────────────────────

    async def _daily_summary(self, phone: str, user) -> str:
        async with AsyncSessionLocal() as db:
            summary = await meal_repo.get_daily_summary(
                db, uuid.UUID(str(user.id)), date.today()
            )

        prompt = DAILY_SUMMARY_PROMPT.format(
            calories_consumed=round(summary.get("total_calories") or 0),
            calories_target=2000,
            protein_consumed=round(summary.get("total_protein_g") or 0, 1),
            protein_target=120,
            meals_logged=summary.get("meals_logged") or 0,
        )
        resp = await self.llm_fast.ainvoke(prompt)
        return resp.content

    # ── General nutrition Q&A ────────────────────────────────────────────────

    async def _answer_nutrition_question(self, text: str, phone: str, user, ctx) -> str:
        system_ctx = NUTRITION_SYSTEM_PROMPT
        if ctx.user_profile:
            system_ctx += f"\n\nUser context: {ctx.user_profile[:300]}"

        messages = [
            {"role": "system", "content": system_ctx},
            *ctx.conversation_history[-4:],
            {"role": "user", "content": text},
        ]
        resp = await self.llm_fast.ainvoke(messages)
        return resp.content


nutrition_agent = NutritionAgent()
