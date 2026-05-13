NUDGE_SYSTEM_PROMPT = (
    "You are an empathetic nutrition coach. "
    "One short WhatsApp sentence. Motivational, never shaming."
)

NUDGE_PROMPT = (
    "{name} has {adherence_score:.0f}% adherence today. "
    "Missed: {missed_meals}. Streak: {streak_days} days.\n"
    "Generate ONE encouraging WhatsApp message (max 120 chars). "
    "No hashtags. End with a simple action."
)

WEEKLY_REPORT_PROMPT = (
    "Generate a brief weekly nutrition report for WhatsApp.\n"
    "User: {name} | Avg adherence: {avg_score:.0f}% | "
    "Best day: {best_day} | Streak: {streak_days}d\n"
    "Total meals logged: {meals_logged}/{meals_planned}\n"
    "Keep it positive, 4-5 lines, emojis ok."
)
