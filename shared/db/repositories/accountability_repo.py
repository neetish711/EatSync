import uuid
from datetime import date, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.orm_models import AccountabilityRecordORM


async def get_or_create_record(
    db: AsyncSession,
    user_id: uuid.UUID,
    record_date: date,
) -> AccountabilityRecordORM:
    result = await db.execute(
        select(AccountabilityRecordORM).where(
            AccountabilityRecordORM.user_id == user_id,
            AccountabilityRecordORM.record_date == record_date,
        )
    )
    existing = result.scalar_one_or_none()
    if existing is not None:
        return existing

    record = AccountabilityRecordORM(
        user_id=user_id,
        record_date=record_date,
    )
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


async def update_score(
    db: AsyncSession,
    user_id: uuid.UUID,
    record_date: date,
    score: float,
    streak: int,
) -> AccountabilityRecordORM:
    await db.execute(
        update(AccountabilityRecordORM)
        .where(
            AccountabilityRecordORM.user_id == user_id,
            AccountabilityRecordORM.record_date == record_date,
        )
        .values(adherence_score=score, streak_days=streak)
    )
    await db.flush()
    result = await db.execute(
        select(AccountabilityRecordORM).where(
            AccountabilityRecordORM.user_id == user_id,
            AccountabilityRecordORM.record_date == record_date,
        )
    )
    return result.scalar_one()


async def get_recent_records(
    db: AsyncSession,
    user_id: uuid.UUID,
    days: int = 7,
) -> list[AccountabilityRecordORM]:
    cutoff = date.today() - timedelta(days=days)
    result = await db.execute(
        select(AccountabilityRecordORM)
        .where(
            AccountabilityRecordORM.user_id == user_id,
            AccountabilityRecordORM.record_date >= cutoff,
        )
        .order_by(AccountabilityRecordORM.record_date.desc())
    )
    return list(result.scalars().all())


async def increment_reminders_sent(
    db: AsyncSession, user_id: uuid.UUID, record_date: date
) -> None:
    record = await get_or_create_record(db, user_id, record_date)
    await db.execute(
        update(AccountabilityRecordORM)
        .where(AccountabilityRecordORM.id == record.id)
        .values(reminders_sent=AccountabilityRecordORM.reminders_sent + 1)
    )
    await db.flush()


async def increment_reminders_responded(
    db: AsyncSession, user_id: uuid.UUID, record_date: date
) -> None:
    record = await get_or_create_record(db, user_id, record_date)
    await db.execute(
        update(AccountabilityRecordORM)
        .where(AccountabilityRecordORM.id == record.id)
        .values(reminders_responded=AccountabilityRecordORM.reminders_responded + 1)
    )
    await db.flush()


async def mark_nudge_sent(
    db: AsyncSession, user_id: uuid.UUID, record_date: date
) -> None:
    record = await get_or_create_record(db, user_id, record_date)
    await db.execute(
        update(AccountabilityRecordORM)
        .where(AccountabilityRecordORM.id == record.id)
        .values(nudge_sent=True)
    )
    await db.flush()


async def mark_voice_call_triggered(
    db: AsyncSession, user_id: uuid.UUID, record_date: date
) -> None:
    record = await get_or_create_record(db, user_id, record_date)
    await db.execute(
        update(AccountabilityRecordORM)
        .where(AccountabilityRecordORM.id == record.id)
        .values(voice_call_triggered=True)
    )
    await db.flush()
