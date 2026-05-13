from typing import TypedDict


class AccountabilityState(TypedDict):
    user_id: str
    wa_phone: str
    user_name: str
    adherence_score: float
    streak_days: int
    meals_logged: int
    meals_planned: int
    calories_consumed: float
    calorie_target: int
    nudge_sent: bool
    voice_triggered: bool
    action: str
