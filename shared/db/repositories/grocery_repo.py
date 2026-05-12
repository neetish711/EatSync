import uuid
from datetime import date, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.orm_models import GroceryCartORM
from shared.models.grocery import CartItem, CartStatus


async def create_cart(
    db: AsyncSession,
    user_id: uuid.UUID,
    week_start: date,
    items: list[CartItem],
) -> GroceryCartORM:
    items_json = [item.model_dump() for item in items]
    estimated_cost = sum(item.price_inr for item in items)

    cart = GroceryCartORM(
        user_id=user_id,
        week_start_date=week_start,
        status=CartStatus.DRAFT,
        items=items_json,
        total_items=len(items),
        estimated_cost_inr=estimated_cost,
    )
    db.add(cart)
    await db.flush()
    await db.refresh(cart)
    return cart


async def get_pending_cart(
    db: AsyncSession, user_id: uuid.UUID
) -> GroceryCartORM | None:
    result = await db.execute(
        select(GroceryCartORM).where(
            GroceryCartORM.user_id == user_id,
            GroceryCartORM.status.in_(
                [CartStatus.DRAFT, CartStatus.PENDING_APPROVAL, CartStatus.APPROVED]
            ),
        ).order_by(GroceryCartORM.created_at.desc())
    )
    return result.scalars().first()


async def get_cart_by_id(
    db: AsyncSession, cart_id: uuid.UUID
) -> GroceryCartORM | None:
    result = await db.execute(
        select(GroceryCartORM).where(GroceryCartORM.id == cart_id)
    )
    return result.scalar_one_or_none()


async def update_status(
    db: AsyncSession, cart_id: uuid.UUID, status: CartStatus
) -> GroceryCartORM:
    await db.execute(
        update(GroceryCartORM)
        .where(GroceryCartORM.id == cart_id)
        .values(status=status, updated_at=datetime.utcnow())
    )
    await db.flush()
    result = await db.execute(select(GroceryCartORM).where(GroceryCartORM.id == cart_id))
    return result.scalar_one()


async def approve_cart(db: AsyncSession, cart_id: uuid.UUID) -> GroceryCartORM:
    now = datetime.utcnow()
    await db.execute(
        update(GroceryCartORM)
        .where(GroceryCartORM.id == cart_id)
        .values(
            status=CartStatus.APPROVED,
            approved_at=now,
            updated_at=now,
        )
    )
    await db.flush()
    result = await db.execute(select(GroceryCartORM).where(GroceryCartORM.id == cart_id))
    return result.scalar_one()


async def submit_cart(
    db: AsyncSession, cart_id: uuid.UUID, instamart_order_id: str
) -> GroceryCartORM:
    now = datetime.utcnow()
    await db.execute(
        update(GroceryCartORM)
        .where(GroceryCartORM.id == cart_id)
        .values(
            status=CartStatus.SUBMITTED,
            instamart_order_id=instamart_order_id,
            submitted_to_instamart_at=now,
            updated_at=now,
        )
    )
    await db.flush()
    result = await db.execute(select(GroceryCartORM).where(GroceryCartORM.id == cart_id))
    return result.scalar_one()


async def get_recent_carts(
    db: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 4,
) -> list[GroceryCartORM]:
    result = await db.execute(
        select(GroceryCartORM)
        .where(GroceryCartORM.user_id == user_id)
        .order_by(GroceryCartORM.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
