import json

from shared.models.meal import FoodItem
from agents.nutrition.indian_foods import lookup_food

ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,
    "lightly_active": 1.375,
    "moderately_active": 1.55,
    "very_active": 1.725,
}


def calculate_nutrition_goals(profile: dict, preferences: dict) -> dict:
    """
    Calculate daily macro targets using the Mifflin-St Jeor equation.

    Args:
        profile:     User profile dict with weight_kg, height_cm, age, gender,
                     activity_level, and health_goals fields.
        preferences: User preferences dict (reserved for future use).

    Returns:
        A dict with keys calories_target, protein_g, carbs_g, fat_g,
        fiber_g, water_ml, calculated_by.
    """
    weight = profile.get("weight_kg") or 70.0
    height = profile.get("height_cm") or 170.0
    age = profile.get("age") or 30
    gender = profile.get("gender") or "male"
    activity = profile.get("activity_level") or "lightly_active"
    goals = profile.get("health_goals") or ["maintenance"]

    # Mifflin-St Jeor BMR
    if gender == "female":
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age + 5

    tdee = bmr * ACTIVITY_MULTIPLIERS.get(activity, 1.375)

    primary_goal = goals[0] if goals else "maintenance"
    if primary_goal == "weight_loss":
        calories = tdee - 500
    elif primary_goal == "muscle_gain":
        calories = tdee + 300
    else:
        calories = tdee

    protein_g = weight * 1.6
    fat_g = calories * 0.25 / 9
    carbs_g = (calories - protein_g * 4 - fat_g * 9) / 4

    return {
        "calories_target": round(calories),
        "protein_g": round(protein_g, 1),
        "carbs_g": round(carbs_g, 1),
        "fat_g": round(fat_g, 1),
        "fiber_g": 25.0,
        "water_ml": 2500,
        "calculated_by": "ai",
    }


async def parse_meal_from_text(
    message: str,
    diet_type: str,
    llm,
) -> list[FoodItem]:
    """
    Parse a free-text meal description into a list of FoodItem objects.

    First attempts LLM-based parsing; falls back to the local Indian foods
    database lookup on failure.
    """
    from agents.nutrition.prompts import MEAL_PARSE_PROMPT

    prompt = MEAL_PARSE_PROMPT.format(message=message, diet_type=diet_type)

    resp = await llm.ainvoke(prompt)
    try:
        raw = resp.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        items_data = json.loads(raw)
        if not isinstance(items_data, list):
            raise ValueError("Expected a JSON array")
        return [FoodItem(**item) for item in items_data]
    except Exception:
        # Fallback: look up first token in local DB
        first_word = message.split(":")[0].strip()
        food_data = lookup_food(first_word)
        if food_data:
            qty = 200.0
            factor = qty / 100.0
            return [
                FoodItem(
                    name=first_word,
                    quantity_g=qty,
                    calories=food_data["calories_per_100g"] * factor,
                    protein_g=food_data["protein_g"] * factor,
                    carbs_g=food_data["carbs_g"] * factor,
                    fat_g=food_data["fat_g"] * factor,
                    fiber_g=(food_data.get("fiber_g") or 0.0) * factor,
                )
            ]
        return []


def compute_remaining_macros(goal: dict, consumed: dict) -> dict:
    """Return the remaining calories and protein for the day."""
    return {
        "calories_remaining": max(
            0,
            (goal.get("calories_target") or 2000) - (consumed.get("calories") or 0),
        ),
        "protein_remaining": max(
            0,
            (goal.get("protein_g") or 120) - (consumed.get("protein_g") or 0),
        ),
    }
