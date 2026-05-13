import re
import uuid
import logging

from agents.base import BaseAgent
from shared.db.session import AsyncSessionLocal
from shared.models.reminder import ReminderCreate, ReminderType
import shared.db.repositories.reminder_repo as reminder_repo

logger = logging.getLogger(__name__)

_REMINDER_TYPE_MAP = {
    "breakfast": ReminderType.MEAL_BREAKFAST,
    "lunch": ReminderType.MEAL_LUNCH,
    "dinner": ReminderType.MEAL_DINNER,
    "snack": ReminderType.EVENING_SNACK,
    "evening": ReminderType.EVENING_SNACK,
    "hydration": ReminderType.HYDRATION,
    "water": ReminderType.HYDRATION,
}


class ReminderAgent(BaseAgent):

    async def handle(self, message: dict, user) -> str:
        text = (message.get("text") or "").strip()
        intent = self._classify_intent(text)

        if intent == "list":
            return await self._list_reminders(str(user.id))
        elif intent == "cancel":
            return await self._cancel_reminder(text, str(user.id))
        elif intent == "set":
            return await self._set_reminder(text, str(user.id))
        return (
            "Reminder help:\n"
            "• 'set lunch reminder 1pm'\n"
            "• 'cancel breakfast reminder'\n"
            "• 'list reminders'"
        )

    # ── Intent ───────────────────────────────────────────────────────────────

    def _classify_intent(self, text: str) -> str:
        text_lower = text.lower()
        if any(w in text_lower for w in ["list", "show", "what reminders", "my reminders"]):
            return "list"
        if any(w in text_lower for w in ["cancel", "stop", "delete", "remove"]):
            return "cancel"
        return "set"

    # ── List ─────────────────────────────────────────────────────────────────

    async def _list_reminders(self, user_id: str) -> str:
        uid = uuid.UUID(user_id)
        async with AsyncSessionLocal() as db:
            reminders = await reminder_repo.get_active_by_user(db, uid)

        if not reminders:
            return "No active reminders. Reply 'set breakfast reminder 8am' to add one."

        lines = ["⏰ *Your Reminders:*"]
        for r in reminders:
            type_display = (r.reminder_type or "").replace("_", " ").title()
            lines.append(f"• {type_display}: {r.scheduled_time}")
        return "\n".join(lines)

    # ── Set ──────────────────────────────────────────────────────────────────

    async def _set_reminder(self, text: str, user_id: str) -> str:
        time_match = re.search(
            r"(\d{1,2}):?(\d{2})?\s*(am|pm)?",
            text,
            re.IGNORECASE,
        )
        if not time_match:
            return "I couldn't find a time. Try: 'set lunch reminder at 1:30pm'"

        hour = int(time_match.group(1))
        minute = int(time_match.group(2) or 0)
        ampm = (time_match.group(3) or "").lower()

        if ampm == "pm" and hour < 12:
            hour += 12
        elif ampm == "am" and hour == 12:
            hour = 0

        time_str = f"{hour:02d}:{minute:02d}"

        # Determine reminder type from text
        text_lower = text.lower()
        reminder_type = ReminderType.MEAL_LUNCH  # default
        for keyword, rtype in _REMINDER_TYPE_MAP.items():
            if keyword in text_lower:
                reminder_type = rtype
                break

        reminder_data = ReminderCreate(
            reminder_type=reminder_type,
            scheduled_time=time_str,
            days_of_week=[1, 2, 3, 4, 5, 6, 7],
            escalate_after_minutes=30,
        )

        uid = uuid.UUID(user_id)
        async with AsyncSessionLocal() as db:
            await reminder_repo.create(db, uid, reminder_data)
            await db.commit()

        type_display = reminder_type.replace("_", " ").title()
        return f"✅ {type_display} reminder set for {time_str}!"

    # ── Cancel ───────────────────────────────────────────────────────────────

    async def _cancel_reminder(self, text: str, user_id: str) -> str:
        text_lower = text.lower()
        reminder_type: ReminderType | None = None
        for keyword, rtype in _REMINDER_TYPE_MAP.items():
            if keyword in text_lower:
                reminder_type = rtype
                break

        if reminder_type is None:
            return "Which reminder? (breakfast / lunch / dinner / snack / water)"

        uid = uuid.UUID(user_id)
        async with AsyncSessionLocal() as db:
            reminders = await reminder_repo.get_active_by_user(db, uid)
            cancelled = 0
            for r in reminders:
                if r.reminder_type == reminder_type:
                    await reminder_repo.deactivate(db, r.id)
                    cancelled += 1
            if cancelled:
                await db.commit()

        type_display = reminder_type.replace("_", " ").title()
        if cancelled:
            return f"✅ {type_display} reminder cancelled."
        return f"No active {type_display.lower()} reminder found."


reminder_agent = ReminderAgent()
