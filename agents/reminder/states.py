from typing import TypedDict


class ReminderState(TypedDict):
    user_id: str
    wa_phone: str
    intent: str
    reminder_type: str | None
    scheduled_time: str | None
    days_of_week: list[int]
    action_result: str
