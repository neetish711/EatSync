import uuid
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.orm_models import MealLogORM
from shared.models.meal import FoodItem, MealLogCreate


async def create_meal_log(
    db: AsyncSession,
    user_id: uuid.UUID,
    meal_data: MealLogCreate,
) -> MealLogORM:
    food_items_json = [item.model_dump() for item in meal_data.food_items]
    total_calories = sum(f.calories for f in meal_data.food_items)
    total_protein_g = sum(f.protein_g for f in meal_data.food_items)
    total_carbs_g = sum(f.carbs_g for f in meal_data.food_items)
    total_fat_g = sum(f.fat_g for f in meal_data.food_items)

    log = MealLogORM(
        user_id=user_id,
        meal_date=meal_data.meal_date or date.today(),
        meal_type=meal_data.meal_type,
        food_items=food_items_json,
        total_calories=total_calories,
        total_protein_g=total_protein_g,
        total_carbs_g=total_carbs_g,
        total_fat_g=total_fat_g,
        source=meal_data.source,
        notes=meal_data.notes,
        logged_at=datetime.utcnow(),
    )
    db.add(log)
    await db.flush()
    await db.refresh(log)
    return log


async def get_today_logs(db: AsyncSession, user_id: uuid.UUID) -> list[MealLogORM]:
    today = date.today()
    return await get_logs_by_date(db, user_id, today)


async def get_logs_by_date(
    db: AsyncSession, user_id: uuid.UUID, target_date: date
) -> list[MealLogORM]:
    result = await db.execute(
        select(MealLogORM)
        .where(MealLogORM.user_id == user_id, MealLogORM.meal_date == target_date)
        .order_by(MealLogORM.logged_at)
    )
    return list(result.scalars().all())


async def get_logs_by_date_range(
    db: AsyncSession,
    user_id: uuid.UUID,
    start: date,
    end: date,
) -> list[MealLogORM]:
    result = await db.execute(
        select(MealLogORM)
        .where(
            MealLogORM.user_id == user_id,
            MealLogORM.meal_date >= start,
            MealLogORM.meal_date <= end,
        )
        .order_by(MealLogORM.meal_date, MealLogORM.logged_at)
    )
    return list(result.scalars().all())


async def get_daily_summary(
    db: AsyncSession, user_id: uuid.UUID, target_date: date
) -> dict:
    result = await db.execute(
        select(
            func.count(MealLogORM.id).label("meals_logged"),
            func.coalesce(func.sum(MealLogORM.total_calories), 0).label("total_calories"),
            func.coalesce(func.sum(MealLogORM.total_protein_g), 0).label("total_protein_g"),
            func.coalesce(func.sum(MealLogORM.total_carbs_g), 0).label("total_carbs_g"),
            func.coalesce(func.sum(MealLogORM.total_fat_g), 0).label("total_fat_g"),
        ).where(
            MealLogORM.user_id == user_id,
            MealLogORM.meal_date == target_date,
        )
    )
    row = result.one()
    return {
        "date": target_date,
        "meals_logged": row.meals_logged,
        "total_calories": float(row.total_calories),
        "total_protein_g": float(row.total_protein_g),
        "total_carbs_g": float(row.total_carbs_g),
        "total_fat_g": float(row.total_fat_g),
    }
