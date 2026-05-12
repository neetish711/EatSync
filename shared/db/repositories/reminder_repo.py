import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.orm_models import ReminderScheduleORM
from shared.models.reminder import ReminderCreate


async def create(
    db: AsyncSession,
    user_id: uuid.UUID,
    reminder_data: ReminderCreate,
) -> ReminderScheduleORM:
    reminder = ReminderScheduleORM(
        user_id=user_id,
        reminder_type=reminder_data.reminder_type,
        scheduled_time=reminder_data.scheduled_time,
        days_of_week=reminder_data.days_of_week,
        escalate_after_minutes=reminder_data.escalate_after_minutes,
        is_active=True,
        snooze_count=0,
    )
    db.add(reminder)
    await db.flush()
    await db.refresh(reminder)
    return reminder


async def get_active_by_user(
    db: AsyncSession, user_id: uuid.UUID
) -> list[ReminderScheduleORM]:
    result = await db.execute(
        select(ReminderScheduleORM).where(
            ReminderScheduleORM.user_id == user_id,
            ReminderScheduleORM.is_active == True,  # noqa: E712
        )
    )
    return list(result.scalars().all())


async def get_due_reminders(
    db: AsyncSession,
    current_time_str: str,
    day_of_week: int,
) -> list[ReminderScheduleORM]:
    """
    Fetch all active reminders scheduled for the given time string (HH:MM)
    and day_of_week (1=Monday ... 7=Sunday) using PostgreSQL JSONB containment.
    """
    result = await db.execute(
        select(ReminderScheduleORM).where(
            ReminderScheduleORM.is_active == True,  # noqa: E712
            ReminderScheduleORM.scheduled_time == current_time_str,
            ReminderScheduleORM.days_of_week.contains([day_of_week]),
        )
    )
    return list(result.scalars().all())


async def deactivate(db: AsyncSession, reminder_id: uuid.UUID) -> None:
    await db.execute(
        update(ReminderScheduleORM)
        .where(ReminderScheduleORM.id == reminder_id)
        .values(is_active=False, updated_at=datetime.utcnow())
    )
    await db.flush()


async def update_last_sent(db: AsyncSession, reminder_id: uuid.UUID) -> None:
    await db.execute(
        update(ReminderScheduleORM)
        .where(ReminderScheduleORM.id == reminder_id)
        .values(last_sent_at=datetime.utcnow(), updated_at=datetime.utcnow())
    )
    await db.flush()


async def increment_snooze(db: AsyncSession, reminder_id: uuid.UUID) -> int:
    result = await db.execute(
        select(ReminderScheduleORM).where(ReminderScheduleORM.id == reminder_id)
    )
    reminder = result.scalar_one()
    new_count = reminder.snooze_count + 1
    await db.execute(
        update(ReminderScheduleORM)
        .where(ReminderScheduleORM.id == reminder_id)
        .values(snooze_count=new_count, updated_at=datetime.utcnow())
    )
    await db.flush()
    return new_count


async def update_celery_task_id(
    db: AsyncSession, reminder_id: uuid.UUID, task_id: str
) -> None:
    await db.execute(
        update(ReminderScheduleORM)
        .where(ReminderScheduleORM.id == reminder_id)
        .values(celery_task_id=task_id, updated_at=datetime.utcnow())
    )
    await db.flush()
