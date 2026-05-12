import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from services.api.dependencies import get_current_user_id
from shared.db.session import get_db
from shared.db.tables import grocery_carts_table

logger = logging.getLogger(__name__)

router = APIRouter()


class CartStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ORDERED = "ordered"


class GroceryItem(BaseModel):
    name: str
    quantity: str
    estimated_price_inr: Optional[float] = None
    category: Optional[str] = None


class GroceryCart(BaseModel):
    id: UUID
    user_id: UUID
    status: CartStatus
    items: list[GroceryItem]
    total_estimated_inr: Optional[float] = None
    week_start_date: Optional[str] = None
    approved_at: Optional[datetime] = None
    rejected_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class CartGenerateRequest(BaseModel):
    week_start_date: Optional[str] = None
    override_prompt: Optional[str] = None


@router.get("/groceries/cart")
async def get_current_cart(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Optional[GroceryCart]:
    """Return the most recent pending (unactioned) grocery cart for the user.

    Returns null if no pending cart exists.
    """
    row = (
        await db.execute(
            select(grocery_carts_table)
            .where(
                grocery_carts_table.c.user_id == UUID(current_user_id),
                grocery_carts_table.c.status == CartStatus.PENDING.value,
            )
            .order_by(grocery_carts_table.c.created_at.desc())
            .limit(1)
        )
    ).mappings().first()

    if row is None:
        return None
    return GroceryCart(**row)


@router.post("/groceries/cart", status_code=202)
async def generate_cart(
    payload: CartGenerateRequest,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Trigger the GroceryAgent to generate a new weekly cart.

    This is an asynchronous operation — the cart is built in the background
    by the LangGraph GroceryAgent and will appear via GET /groceries/cart
    once ready. The endpoint returns the cart_id immediately.
    """
    from workflows.grocery_agent import run_grocery_agent  # lazy import

    cart_id = uuid4()
    now = datetime.now(tz=timezone.utc)

    await db.execute(
        grocery_carts_table.insert().values(
            id=cart_id,
            user_id=UUID(current_user_id),
            status=CartStatus.PENDING.value,
            items=[],
            week_start_date=payload.week_start_date,
            created_at=now,
            updated_at=now,
        )
    )
    await db.commit()

    # Fire-and-forget: the agent will update the cart row when done
    import asyncio

    asyncio.create_task(
        run_grocery_agent(
            user_id=current_user_id,
            cart_id=str(cart_id),
            override_prompt=payload.override_prompt,
        )
    )

    logger.info("Grocery cart generation triggered: user=%s cart_id=%s", current_user_id, cart_id)
    return {"cart_id": str(cart_id), "status": "generating"}


@router.post("/groceries/cart/{cart_id}/approve")
async def approve_cart(
    cart_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> GroceryCart:
    """Approve a pending grocery cart, triggering the order placement flow."""
    cart = await _get_cart_or_404(cart_id, current_user_id, db)

    if cart["status"] != CartStatus.PENDING.value:
        raise HTTPException(
            status_code=409,
            detail=f"Cart is already {cart['status']} and cannot be approved",
        )

    now = datetime.now(tz=timezone.utc)
    await db.execute(
        update(grocery_carts_table)
        .where(grocery_carts_table.c.id == cart_id)
        .values(status=CartStatus.APPROVED.value, approved_at=now, updated_at=now)
    )
    await db.commit()
    logger.info("Grocery cart approved: cart_id=%s user=%s", cart_id, current_user_id)

    row = (
        await db.execute(
            select(grocery_carts_table).where(grocery_carts_table.c.id == cart_id)
        )
    ).mappings().first()
    return GroceryCart(**row)


@router.post("/groceries/cart/{cart_id}/reject")
async def reject_cart(
    cart_id: UUID,
    body: dict,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> GroceryCart:
    """Reject a pending grocery cart with an optional reason.

    Request body: {"reason": "too expensive"} (optional)
    """
    cart = await _get_cart_or_404(cart_id, current_user_id, db)

    if cart["status"] != CartStatus.PENDING.value:
        raise HTTPException(
            status_code=409,
            detail=f"Cart is already {cart['status']} and cannot be rejected",
        )

    reason = body.get("reason", "")
    now = datetime.now(tz=timezone.utc)
    await db.execute(
        update(grocery_carts_table)
        .where(grocery_carts_table.c.id == cart_id)
        .values(
            status=CartStatus.REJECTED.value,
            rejected_reason=reason,
            updated_at=now,
        )
    )
    await db.commit()
    logger.info("Grocery cart rejected: cart_id=%s user=%s reason=%s", cart_id, current_user_id, reason)

    row = (
        await db.execute(
            select(grocery_carts_table).where(grocery_carts_table.c.id == cart_id)
        )
    ).mappings().first()
    return GroceryCart(**row)


@router.get("/groceries/history")
async def get_cart_history(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[GroceryCart]:
    """Return all past grocery carts for the user, newest first."""
    rows = (
        await db.execute(
            select(grocery_carts_table)
            .where(grocery_carts_table.c.user_id == UUID(current_user_id))
            .order_by(grocery_carts_table.c.created_at.desc())
        )
    ).mappings().all()

    return [GroceryCart(**row) for row in rows]


async def _get_cart_or_404(cart_id: UUID, current_user_id: str, db: AsyncSession) -> dict:
    """Fetch a cart row, enforcing ownership. Raises 404/403 as appropriate."""
    row = (
        await db.execute(
            select(grocery_carts_table).where(grocery_carts_table.c.id == cart_id)
        )
    ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="Cart not found")
    if str(row["user_id"]) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return dict(row)
