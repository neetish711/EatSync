CART_GENERATION_SYSTEM_PROMPT = """You are a grocery planning assistant for Indian households.
Generate a practical weekly grocery list based on the user's diet type, health goals, and calorie target.
Focus on locally available Indian ingredients. Output valid JSON only."""

CART_GENERATION_PROMPT = """User profile:
- Diet type: {diet_type}
- Weekly calorie target: ~{calories_per_day} kcal/day
- Preferred cuisines: {cuisines}
- Allergies/avoid: {allergies}
- Budget: ₹{budget_weekly} per week

Generate a grocery list as JSON array:
[{{"name": "item_name", "quantity": "amount+unit", "category": "vegetables|fruits|grains|protein|dairy|spices|other", "estimated_price_inr": 0}}]

Keep total under ₹{budget_weekly}. Include 15-20 items. Output JSON only."""

CART_APPROVAL_MESSAGE = "🛒 *Weekly Grocery List*\nHere's your AI-generated cart:"
