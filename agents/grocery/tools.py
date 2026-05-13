import json
import uuid
import logging

from langchain_google_genai import ChatGoogleGenerativeAI

from agents.grocery.prompts import CART_GENERATION_SYSTEM_PROMPT, CART_GENERATION_PROMPT
from shared.config import settings
from shared.db.session import AsyncSessionLocal
from shared.db.orm_models import UserORM, UserPreferencesORM, NutritionGoalORM
from sqlalchemy import select

logger = logging.getLogger(__name__)

_llm = ChatGoogleGenerativeAI(
    model=settings.gemini_model,
    google_api_key=settings.google_api_key,
    temperature=0.3,
)


async def generate_grocery_cart(user_id: uuid.UUID) -> list[dict]:
    async with AsyncSessionLocal() as db:
        user = await db.get(UserORM, user_id)
        prefs = (await db.execute(
            select(UserPreferencesORM).where(UserPreferencesORM.user_id == user_id)
        )).scalar_one_or_none()
        goal = (await db.execute(
            select(NutritionGoalORM)
            .where(NutritionGoalORM.user_id == user_id)
            .order_by(NutritionGoalORM.created_at.desc())
        )).scalar_one_or_none()

    diet_type = (prefs.diet_type if prefs else "vegetarian") or "vegetarian"
    calories = (goal.calories_target if goal else 1800)
    cuisines = ", ".join(prefs.cuisine_preferences or ["North Indian"]) if prefs else "North Indian"
    allergies = ", ".join(prefs.allergies or ["none"]) if prefs else "none"
    budget = float(prefs.budget_weekly_inr or 1500) if prefs else 1500

    prompt = CART_GENERATION_PROMPT.format(
        diet_type=diet_type,
        calories_per_day=calories,
        cuisines=cuisines,
        allergies=allergies,
        budget_weekly=int(budget),
    )

    resp = await _llm.ainvoke([
        {"role": "system", "content": CART_GENERATION_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])

    raw = resp.content.strip()
    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        items = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Cart generation JSON parse failed, using fallback")
        items = _fallback_cart(diet_type)

    return items[:20]


def _fallback_cart(diet_type: str) -> list[dict]:
    base = [
        {"name": "Spinach", "quantity": "500g", "category": "vegetables", "estimated_price_inr": 30},
        {"name": "Tomatoes", "quantity": "1kg", "category": "vegetables", "estimated_price_inr": 40},
        {"name": "Onions", "quantity": "1kg", "category": "vegetables", "estimated_price_inr": 35},
        {"name": "Potatoes", "quantity": "1kg", "category": "vegetables", "estimated_price_inr": 30},
        {"name": "Brown Rice", "quantity": "2kg", "category": "grains", "estimated_price_inr": 120},
        {"name": "Whole Wheat Atta", "quantity": "5kg", "category": "grains", "estimated_price_inr": 200},
        {"name": "Moong Dal", "quantity": "500g", "category": "protein", "estimated_price_inr": 80},
        {"name": "Chana Dal", "quantity": "500g", "category": "protein", "estimated_price_inr": 70},
        {"name": "Curd", "quantity": "500g", "category": "dairy", "estimated_price_inr": 50},
        {"name": "Milk", "quantity": "2L", "category": "dairy", "estimated_price_inr": 100},
        {"name": "Bananas", "quantity": "12 pcs", "category": "fruits", "estimated_price_inr": 60},
        {"name": "Apples", "quantity": "6 pcs", "category": "fruits", "estimated_price_inr": 120},
    ]
    if diet_type not in ("vegan", "vegetarian"):
        base.append({"name": "Chicken Breast", "quantity": "500g", "category": "protein", "estimated_price_inr": 200})
    return base


def format_cart_for_whatsapp(cart) -> str:
    items = cart.items if hasattr(cart, "items") else []
    total = float(cart.estimated_cost_inr or 0)

    categories: dict[str, list] = {}
    for item in items:
        cat = item.get("category", "other").title()
        categories.setdefault(cat, []).append(item)

    lines = []
    for cat, cat_items in sorted(categories.items()):
        lines.append(f"*{cat}*")
        for i in cat_items:
            price = i.get("estimated_price_inr", 0)
            lines.append(f"  • {i['name']} — {i['quantity']} (₹{price})")

    lines.append(f"\n💰 *Estimated total: ₹{total:.0f}*")
    return "\n".join(lines)
