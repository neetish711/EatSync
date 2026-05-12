import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.orm_models import UserORM
from shared.models.user import OnboardingStatus


async def get_by_id(db: AsyncSession, user_id: uuid.UUID) -> UserORM | None:
    result = await db.execute(select(UserORM).where(UserORM.id == user_id))
    return result.scalar_one_or_none()


async def get_by_phone(db: AsyncSession, phone: str) -> UserORM | None:
    result = await db.execute(
        select(UserORM).where(UserORM.wa_phone_number == phone)
    )
    return result.scalar_one_or_none()


async def create(
    db: AsyncSession,
    phone: str,
    display_name: str | None = None,
) -> UserORM:
    user = UserORM(
        wa_phone_number=phone,
        display_name=display_name,
        onboarding_status=OnboardingStatus.NOT_STARTED,
        onboarding_step=0,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def update_onboarding_step(
    db: AsyncSession,
    user_id: uuid.UUID,
    step: int,
    status: OnboardingStatus,
) -> UserORM:
    await db.execute(
        update(UserORM)
        .where(UserORM.id == user_id)
        .values(
            onboarding_step=step,
            onboarding_status=status,
            updated_at=datetime.utcnow(),
        )
    )
    await db.flush()
    result = await db.execute(select(UserORM).where(UserORM.id == user_id))
    return result.scalar_one()


async def update_display_name(
    db: AsyncSession,
    user_id: uuid.UUID,
    name: str,
) -> UserORM:
    await db.execute(
        update(UserORM)
        .where(UserORM.id == user_id)
        .values(display_name=name, updated_at=datetime.utcnow())
    )
    await db.flush()
    result = await db.execute(select(UserORM).where(UserORM.id == user_id))
    return result.scalar_one()


async def get_active_users(db: AsyncSession) -> list[UserORM]:
    result = await db.execute(
        select(UserORM).where(UserORM.is_active == True)  # noqa: E712
    )
    return list(result.scalars().all())
