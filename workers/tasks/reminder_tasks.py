import asyncio
import logging
from datetime import date, datetime, timedelta

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)

_TYPE_META: dict[str, tuple[str, str]] = {
    "meal_breakfast": ("🌅", "breakfast"),
    "meal_lunch": ("☀️", "lunch"),
    "meal_dinner": ("🌙", "dinner"),
    "evening_snack": ("🍎", "evening snack"),
    "hydration": ("💧", "water"),
    "hydration_morning": ("💧", "water"),
    "hydration_afternoon": ("💧", "water"),
    "workout": ("💪", "workout"),
}


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_reminder(
    self,
    reminder_id: str,
    user_id: str,
    phone: str,
    reminder_type: str,
    user_name: str,
) -> None:
    """Send a scheduled reminder to a user via WhatsApp."""

    async def _send() -> None:
        from shared.db.repositories import accountability_repo, reminder_repo
        from shared.db.session import AsyncSessionLocal
        from shared.utils.whatsapp_formatter import wa_sender

        emoji, label = _TYPE_META.get(reminder_type, ("⏰", reminder_type.replace("_", " ")))

        if "hydration" in reminder_type:
            text = (
                f"{emoji} Time to hydrate, {user_name}! "
                f"Aim for a glass of water right now. 🥤"
            )
        else:
            text = (
                f"{emoji} Hey {user_name}! Time for {label}. "
                f"What are you having? Reply to log it! 🍱"
            )

        await wa_sender.send_text(phone, text)

        import uuid

        async with AsyncSessionLocal() as db:
            await reminder_repo.update_last_sent(db, uuid.UUID(reminder_id))
            await accountability_repo.increment_reminders_sent(
                db, uuid.UUID(user_id), date.today()
            )
            await db.commit()

        # Schedule a response-check 30 minutes later
        check_reminder_response.apply_async(
            args=[reminder_id, user_id, phone, user_name],
            countdown=30 * 60,
        )

    try:
        asyncio.run(_send())
    except Exception as exc:
        logger.error("send_reminder failed for reminder_id=%s: %s", reminder_id, exc)
        raise self.retry(exc=exc)


@celery_app.task(bind=True, max_retries=2, default_retry_delay=120)
def check_reminder_response(
    self,
    reminder_id: str,
    user_id: str,
    phone: str,
    user_name: str,
) -> None:
    """Check if the user logged a meal after the reminder. Escalate if not."""

    async def _check() -> None:
        import uuid

        from shared.db.repositories import accountability_repo, meal_repo, reminder_repo
        from shared.db.session import AsyncSessionLocal
        from shared.utils.whatsapp_formatter import wa_sender

        async with AsyncSessionLocal() as db:
            recent_logs = await meal_repo.get_logs_by_date(
                db, uuid.UUID(user_id), date.today()
            )

            cutoff = datetime.utcnow() - timedelta(minutes=45)
            responded = any(
                log.logged_at is not None and log.logged_at > cutoff
                for log in recent_logs
            )

            if responded:
                await accountability_repo.increment_reminders_responded(
                    db, uuid.UUID(user_id), date.today()
                )
                await db.commit()
                logger.info(
                    "User %s responded to reminder %s", user_id, reminder_id
                )
                return

            snooze_count = await reminder_repo.increment_snooze(
                db, uuid.UUID(reminder_id)
            )
            await db.commit()

        if snooze_count >= 3:
            trigger_voice_escalation_check.delay(user_id, phone, user_name)
        else:
            await wa_sender.send_text(
                phone,
                f"👋 Just checking in, {user_name}! Don't forget to log your meal.\n"
                f"Quick log: 'had dal rice for lunch' works perfectly! 🍱",
            )

    try:
        asyncio.run(_check())
    except Exception as exc:
        logger.error(
            "check_reminder_response failed for reminder_id=%s: %s", reminder_id, exc
        )
        raise self.retry(exc=exc)


@celery_app.task
def trigger_voice_escalation_check(user_id: str, phone: str, user_name: str) -> None:
    """Escalate to voice call during business hours."""

    async def _trigger() -> None:
        from shared.utils.time_utils import get_ist_hour

        hour = get_ist_hour()
        if 9 <= hour <= 20:
            from agents.voice.agent import voice_agent

            await voice_agent.escalate(user_id, phone, user_name, streak=0)

    asyncio.run(_trigger())


@celery_app.task
def schedule_default_reminders(user_id: str, profile_draft: dict) -> None:
    """Schedule default reminders after onboarding completion."""

    async def _schedule() -> None:
        import uuid

        from shared.db.repositories import reminder_repo
        from shared.db.session import AsyncSessionLocal
        from shared.models.reminder import ReminderCreate, ReminderType
        from shared.utils.time_utils import calculate_smart_reminder_times

        wake = profile_draft.get("wake_time", "07:00")
        sleep = profile_draft.get("sleep_time", "23:00")
        work_start = profile_draft.get("work_start_time", "09:00")

        times = calculate_smart_reminder_times(wake, sleep, work_start)

        # Map time keys to ReminderType enum values
        type_map = {
            "meal_breakfast": ReminderType.MEAL_BREAKFAST,
            "meal_lunch": ReminderType.MEAL_LUNCH,
            "meal_dinner": ReminderType.MEAL_DINNER,
            "hydration_morning": ReminderType.HYDRATION,
            "hydration_afternoon": ReminderType.HYDRATION,
        }

        async with AsyncSessionLocal() as db:
            for key, scheduled_time in times.items():
                r_type = type_map.get(key)
                if r_type is None:
                    continue
                data = ReminderCreate(
                    reminder_type=r_type,
                    scheduled_time=scheduled_time,
                    days_of_week=[1, 2, 3, 4, 5, 6, 7],
                )
                await reminder_repo.create(db, uuid.UUID(user_id), data)
            await db.commit()

        logger.info("Default reminders scheduled for user %s", user_id)

    asyncio.run(_schedule())
