import logging
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.api.dependencies import get_current_user_id
from shared.db.session import get_db
from shared.db.tables import meal_logs_table
from shared.models.meal import MealLog, MealLogCreate

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/meals")
async def get_meals(
    meal_date: date = Query(..., description="Date in YYYY-MM-DD format"),
    user_id: UUID = Query(..., description="User UUID"),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[MealLog]:
    """Return all meal logs for a specific user on a given date.

    The caller must be the owner of the requested user_id.
    """
    if str(user_id) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    rows = (
        await db.execute(
            select(meal_logs_table).where(
                meal_logs_table.c.user_id == user_id,
                meal_logs_table.c.meal_date == meal_date,
            )
        )
    ).mappings().all()

    return [MealLog(**row) for row in rows]


@router.get("/meals/today")
async def get_todays_meals(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[MealLog]:
    """Return all meal logs for the authenticated user for today (UTC date)."""
    today = date.today()

    rows = (
        await db.execute(
            select(meal_logs_table).where(
                meal_logs_table.c.user_id == UUID(current_user_id),
                meal_logs_table.c.meal_date == today,
            )
        )
    ).mappings().all()

    return [MealLog(**row) for row in rows]


@router.post("/meals", status_code=201)
async def create_meal(
    payload: MealLogCreate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> MealLog:
    """Log a meal for the authenticated user.

    Totals (calories, protein, carbs, fat) are computed automatically from
    the food_items list before persisting.
    """
    user_uuid = UUID(current_user_id)
    meal_log = MealLog(
        id=uuid4(),
        user_id=user_uuid,
        logged_at=datetime.now(tz=timezone.utc),
        meal_date=payload.meal_date or date.today(),
        meal_type=payload.meal_type,
        food_items=payload.food_items,
        notes=payload.notes,
        source=payload.source,
    )
    meal_log.compute_totals()

    await db.execute(
        meal_logs_table.insert().values(
            id=meal_log.id,
            user_id=meal_log.user_id,
            logged_at=meal_log.logged_at,
            meal_date=meal_log.meal_date,
            meal_type=meal_log.meal_type.value,
            food_items=[item.model_dump() for item in meal_log.food_items],
            total_calories=meal_log.total_calories,
            total_protein_g=meal_log.total_protein_g,
            total_carbs_g=meal_log.total_carbs_g,
            total_fat_g=meal_log.total_fat_g,
            source=meal_log.source,
            notes=meal_log.notes,
            created_at=meal_log.created_at,
        )
    )
    await db.commit()
    logger.info("Meal logged: user=%s meal_type=%s", user_uuid, meal_log.meal_type)
    return meal_log


@router.delete("/meals/{meal_id}", status_code=204)
async def delete_meal(
    meal_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Hard-delete a meal log. Only the owning user may delete."""
    row = (
        await db.execute(
            select(meal_logs_table).where(meal_logs_table.c.id == meal_id)
        )
    ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="Meal log not found")

    if str(row["user_id"]) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    await db.execute(delete(meal_logs_table).where(meal_logs_table.c.id == meal_id))
    await db.commit()
    logger.info("Meal deleted: meal_id=%s user=%s", meal_id, current_user_id)
