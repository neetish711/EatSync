import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from services.api.dependencies import get_current_user_id
from shared.db.session import get_db
from shared.db.tables import reminder_schedules_table

logger = logging.getLogger(__name__)

router = APIRouter()


class ReminderType(str, Enum):
    MEAL_LOG = "meal_log"
    WATER = "water"
    WEIGH_IN = "weigh_in"
    GROCERY = "grocery"
    CUSTOM = "custom"


class ReminderSchedule(BaseModel):
    id: UUID
    user_id: UUID
    reminder_type: ReminderType
    cron_expression: str
    message_template: str
    is_active: bool = True
    created_at: datetime
    updated_at: datetime


class ReminderCreate(BaseModel):
    reminder_type: ReminderType
    cron_expression: str
    message_template: str

    @field_validator("cron_expression")
    @classmethod
    def validate_cron(cls, v: str) -> str:
        parts = v.strip().split()
        if len(parts) not in (5, 6):
            raise ValueError(
                "cron_expression must have 5 fields (min hour dom mon dow) "
                "or 6 fields with seconds prefix"
            )
        return v.strip()


class ReminderUpdate(BaseModel):
    cron_expression: Optional[str] = None
    message_template: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("cron_expression")
    @classmethod
    def validate_cron(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        parts = v.strip().split()
        if len(parts) not in (5, 6):
            raise ValueError(
                "cron_expression must have 5 fields (min hour dom mon dow) "
                "or 6 fields with seconds prefix"
            )
        return v.strip()


@router.get("/reminders")
async def list_reminders(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[ReminderSchedule]:
    """Return all reminder schedules for the authenticated user (active and inactive)."""
    rows = (
        await db.execute(
            select(reminder_schedules_table)
            .where(reminder_schedules_table.c.user_id == UUID(current_user_id))
            .order_by(reminder_schedules_table.c.created_at.asc())
        )
    ).mappings().all()

    return [ReminderSchedule(**row) for row in rows]


@router.post("/reminders", status_code=201)
async def create_reminder(
    payload: ReminderCreate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> ReminderSchedule:
    """Create a new reminder schedule for the authenticated user."""
    now = datetime.now(tz=timezone.utc)
    reminder_id = uuid4()

    await db.execute(
        reminder_schedules_table.insert().values(
            id=reminder_id,
            user_id=UUID(current_user_id),
            reminder_type=payload.reminder_type.value,
            cron_expression=payload.cron_expression,
            message_template=payload.message_template,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
    )
    await db.commit()
    logger.info(
        "Reminder created: user=%s type=%s cron=%s",
        current_user_id,
        payload.reminder_type,
        payload.cron_expression,
    )

    row = (
        await db.execute(
            select(reminder_schedules_table).where(
                reminder_schedules_table.c.id == reminder_id
            )
        )
    ).mappings().first()
    return ReminderSchedule(**row)


@router.patch("/reminders/{reminder_id}")
async def update_reminder(
    reminder_id: UUID,
    payload: ReminderUpdate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> ReminderSchedule:
    """Update a reminder's cron expression, message template, or active flag."""
    await _get_reminder_or_404(reminder_id, current_user_id, db)

    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=422, detail="No fields to update")

    updates["updated_at"] = datetime.now(tz=timezone.utc)
    await db.execute(
        update(reminder_schedules_table)
        .where(reminder_schedules_table.c.id == reminder_id)
        .values(**updates)
    )
    await db.commit()

    row = (
        await db.execute(
            select(reminder_schedules_table).where(
                reminder_schedules_table.c.id == reminder_id
            )
        )
    ).mappings().first()
    return ReminderSchedule(**row)


@router.delete("/reminders/{reminder_id}", status_code=204)
async def deactivate_reminder(
    reminder_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Deactivate a reminder (soft-delete: sets is_active=False).

    The schedule row is retained for audit history; the Celery beat scheduler
    will skip inactive reminders.
    """
    await _get_reminder_or_404(reminder_id, current_user_id, db)

    now = datetime.now(tz=timezone.utc)
    await db.execute(
        update(reminder_schedules_table)
        .where(reminder_schedules_table.c.id == reminder_id)
        .values(is_active=False, updated_at=now)
    )
    await db.commit()
    logger.info("Reminder deactivated: reminder_id=%s user=%s", reminder_id, current_user_id)


async def _get_reminder_or_404(
    reminder_id: UUID, current_user_id: str, db: AsyncSession
) -> dict:
    """Fetch a reminder row and enforce ownership."""
    row = (
        await db.execute(
            select(reminder_schedules_table).where(
                reminder_schedules_table.c.id == reminder_id
            )
        )
    ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    if str(row["user_id"]) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return dict(row)
