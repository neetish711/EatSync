REMINDER_PARSE_PROMPT = """Extract reminder details from this message. Return JSON only.

Message: {message}

Return: {{"type": "breakfast|lunch|dinner|snack|hydration|custom", "time": "HH:MM (24h)", "days": [1-7 for Mon-Sun, empty means all days]}}

If you cannot determine, return {{"error": "unclear"}}"""

REMINDER_CONFIRMATION_TEMPLATES = {
    "meal_breakfast": "🌅 Breakfast reminder set for {time}. I'll nudge you daily!",
    "meal_lunch": "🍽️ Lunch reminder set for {time}. Stay nourished!",
    "meal_dinner": "🌙 Dinner reminder set for {time}. Eat well tonight!",
    "evening_snack": "🍎 Evening snack reminder set for {time}.",
    "hydration": "💧 Water reminder set for {time}. Stay hydrated!",
    "weekly_grocery": "🛒 Grocery reminder set for {time} on Sundays.",
}
