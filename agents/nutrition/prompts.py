NUTRITION_SYSTEM_PROMPT = (
    "You are EatSync's nutrition coach. Expert in Indian cuisine and macros.\n"
    "Rules: Be concise (WhatsApp). Use Indian food terminology. Always give calorie+protein info."
)

MEAL_PARSE_PROMPT = """Parse meal from text. Output JSON array only.
Text: "{message}"
Diet type: {diet_type}
Format: [{{"name":"food","quantity_g":100,"calories":0,"protein_g":0,"carbs_g":0,"fat_g":0}}]
Estimate portions if not specified. Use Indian nutrition standards."""

MEAL_SUGGESTION_PROMPT = """Suggest {meal_type} for {diet_type} diet.
Goals: {calories_remaining}kcal remaining today, need {protein_remaining}g more protein.
Context: {user_context}
Give 2-3 specific Indian meal options with rough macros. Keep it concise."""

DAILY_SUMMARY_PROMPT = """Create brief nutrition summary for WhatsApp.
Consumed: {calories_consumed}kcal / {calories_target}kcal | {protein_consumed}g / {protein_target}g protein
Meals logged: {meals_logged}
Keep it to 3-4 lines with emojis. Encouraging tone."""
