ESCALATION_THRESHOLDS = {
    "min_ignored_reminders_for_call": 3,
    "min_consecutive_miss_days": 2,
    "min_hours_since_last_log": 10,
    "max_calls_per_week": 2,
    "call_allowed_hours": (9, 20),
}


def calculate_adherence_score(record: dict) -> float:
    """
    Compute a 0-100 adherence score from the day's record dict.

    Scoring breakdown:
        Meal logging     — 40 pts  (meals_logged / meals_planned)
        Calorie accuracy — 30 pts  (85-110% of target = full marks)
        Protein adequacy — 20 pts  (≥85% of target = full marks)
        Reminder response— 10 pts  (reminders_responded / reminders_sent)
    """
    meals_planned = max(record.get("meals_planned") or 3, 1)
    meals_logged = record.get("meals_logged") or 0
    calories_consumed = record.get("calories_consumed") or 0
    calorie_target = record.get("calorie_target") or 2000
    protein_consumed = record.get("protein_consumed_g") or 0
    protein_target = record.get("protein_target_g") or 120
    reminders_sent = max(record.get("reminders_sent") or 1, 1)
    reminders_responded = record.get("reminders_responded") or 0

    # Meal logging component (40 pts)
    meal_score = (meals_logged / meals_planned) * 40

    # Calorie accuracy component (30 pts)
    calorie_ratio = calories_consumed / calorie_target
    if 0.85 <= calorie_ratio <= 1.10:
        calorie_score = 30.0
    elif 0.70 <= calorie_ratio <= 1.20:
        calorie_score = 20.0
    else:
        calorie_score = 10.0

    # Protein adequacy component (20 pts)
    protein_ratio = protein_consumed / protein_target
    if protein_ratio >= 0.85:
        protein_score = 20.0
    elif protein_ratio >= 0.65:
        protein_score = 12.0
    else:
        protein_score = 6.0

    # Reminder response component (10 pts)
    response_score = (reminders_responded / reminders_sent) * 10

    return round(min(100.0, meal_score + calorie_score + protein_score + response_score), 1)


def should_escalate_to_voice(recent_scores: list[float], snooze_streak: int) -> bool:
    """
    Return True if the user's engagement pattern warrants a voice call escalation.

    Conditions (any one triggers escalation):
    - Snooze streak reaches the threshold (user repeatedly dismissing reminders).
    - Last 2+ days all scored below 50 (consistent low engagement).
    """
    if snooze_streak >= ESCALATION_THRESHOLDS["min_ignored_reminders_for_call"]:
        return True
    if len(recent_scores) >= 2 and all(s < 50 for s in recent_scores[-2:]):
        return True
    return False
