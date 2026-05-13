import uuid
import logging
from datetime import datetime

import pytz

from shared.db.session import AsyncSessionLocal
from shared.models.reminder import ReminderCreate, ReminderType
import shared.db.repositories.reminder_repo as reminder_repo

logger = logging.getLogger(__name__)
IST = pytz.timezone("Asia/Kolkata")


async def schedule_default_reminders(user_id: str, wake_time: str = "07:00", sleep_time: str = "23:00") -> None:
    """Create default meal and hydration reminders for a new user."""
    uid = uuid.UUID(user_id)
    defaults = [
        ReminderCreate(
            reminder_type=ReminderType.MEAL_BREAKFAST,
            scheduled_time="08:00",
            days_of_week=[1, 2, 3, 4, 5, 6, 7],
            escalate_after_minutes=30,
        ),
        ReminderCreate(
            reminder_type=ReminderType.MEAL_LUNCH,
            scheduled_time="13:00",
            days_of_week=[1, 2, 3, 4, 5, 6, 7],
            escalate_after_minutes=30,
        ),
        ReminderCreate(
            reminder_type=ReminderType.MEAL_DINNER,
            scheduled_time="20:00",
            days_of_week=[1, 2, 3, 4, 5, 6, 7],
            escalate_after_minutes=30,
        ),
        ReminderCreate(
            reminder_type=ReminderType.HYDRATION,
            scheduled_time="10:00",
            days_of_week=[1, 2, 3, 4, 5, 6, 7],
            escalate_after_minutes=60,
        ),
        ReminderCreate(
            reminder_type=ReminderType.HYDRATION,
            scheduled_time="15:00",
            days_of_week=[1, 2, 3, 4, 5, 6, 7],
            escalate_after_minutes=60,
        ),
    ]

    async with AsyncSessionLocal() as db:
        for r in defaults:
            await reminder_repo.create(db, uid, r)
        await db.commit()

    logger.info("Default reminders scheduled for user %s", user_id)


def is_within_active_hours(hour_ist: int) -> bool:
    return 7 <= hour_ist <= 22


def format_reminders_list(reminders: list) -> str:
    if not reminders:
        return "No active reminders."
    lines = ["⏰ *Active Reminders:*"]
    for r in reminders:
        label = (r.reminder_type or "").replace("_", " ").title()
        lines.append(f"• {label}: {r.scheduled_time}")
    return "\n".join(lines)
