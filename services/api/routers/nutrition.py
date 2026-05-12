import logging
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.api.dependencies import get_current_user_id
from shared.db.session import get_db
from shared.db.tables import meal_logs_table, nutrition_goals_table
from shared.models.meal import DailyNutritionSummary, NutritionGoal

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/nutrition/goals")
async def get_nutrition_goals(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[NutritionGoal]:
    """Return all active nutrition goals for the authenticated user.

    A goal is considered active when its effective_to date is NULL or in the future.
    """
    today = date.today()
    rows = (
        await db.execute(
            select(nutrition_goals_table).where(
                nutrition_goals_table.c.user_id == UUID(current_user_id),
                (nutrition_goals_table.c.effective_to == None)  # noqa: E711
                | (nutrition_goals_table.c.effective_to >= today),
            )
        )
    ).mappings().all()

    return [NutritionGoal(**row) for row in rows]


@router.get("/nutrition/summary")
async def get_nutrition_summary(
    summary_date: date = Query(default=None, alias="date", description="YYYY-MM-DD; defaults to today"),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> DailyNutritionSummary:
    """Return daily nutrition progress versus active goals.

    Aggregates all meal logs for the given date and compares them against the
    currently active nutrition goal. If no goal exists, targets default to 0.
    """
    target_date = summary_date or date.today()
    user_uuid = UUID(current_user_id)

    # Fetch all meal logs for the day
    meal_rows = (
        await db.execute(
            select(meal_logs_table).where(
                meal_logs_table.c.user_id == user_uuid,
                meal_logs_table.c.meal_date == target_date,
            )
        )
    ).mappings().all()

    calories_consumed = sum(r.get("total_calories") or 0 for r in meal_rows)
    protein_consumed = sum(r.get("total_protein_g") or 0 for r in meal_rows)
    carbs_consumed = sum(r.get("total_carbs_g") or 0 for r in meal_rows)
    fat_consumed = sum(r.get("total_fat_g") or 0 for r in meal_rows)
    meals_logged = len(meal_rows)

    # Fetch the most recent active goal
    goal_row = (
        await db.execute(
            select(nutrition_goals_table)
            .where(
                nutrition_goals_table.c.user_id == user_uuid,
                nutrition_goals_table.c.effective_from <= target_date,
                (nutrition_goals_table.c.effective_to == None)  # noqa: E711
                | (nutrition_goals_table.c.effective_to >= target_date),
            )
            .order_by(nutrition_goals_table.c.effective_from.desc())
            .limit(1)
        )
    ).mappings().first()

    calories_target = goal_row["calories_target"] if goal_row else 0
    protein_target = goal_row["protein_g"] if goal_row else 0

    adherence_pct = (
        round((calories_consumed / calories_target) * 100, 1)
        if calories_target > 0
        else 0.0
    )

    return DailyNutritionSummary(
        date=target_date,
        calories_consumed=round(calories_consumed, 1),
        calories_target=calories_target,
        protein_consumed_g=round(protein_consumed, 1),
        protein_target_g=protein_target,
        carbs_consumed_g=round(carbs_consumed, 1),
        fat_consumed_g=round(fat_consumed, 1),
        meals_logged=meals_logged,
        water_ml_consumed=0,  # water logging not yet implemented
        adherence_pct=adherence_pct,
    )


@router.post("/nutrition/goals", status_code=201)
async def create_nutrition_goal(
    payload: NutritionGoal,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> NutritionGoal:
    """Manually set a nutrition goal for the authenticated user.

    This endpoint allows the web dashboard to override AI-calculated goals.
    The new goal's effective_from defaults to today; any overlapping active
    goal is not automatically terminated (handled by the AI agent).
    """
    goal = NutritionGoal(
        id=uuid4(),
        user_id=UUID(current_user_id),
        effective_from=payload.effective_from or date.today(),
        effective_to=payload.effective_to,
        calories_target=payload.calories_target,
        protein_g=payload.protein_g,
        carbs_g=payload.carbs_g,
        fat_g=payload.fat_g,
        fiber_g=payload.fiber_g,
        water_ml=payload.water_ml,
        calculated_by="manual",
        notes=payload.notes,
        created_at=datetime.now(tz=timezone.utc),
    )

    await db.execute(
        nutrition_goals_table.insert().values(
            id=goal.id,
            user_id=goal.user_id,
            effective_from=goal.effective_from,
            effective_to=goal.effective_to,
            calories_target=goal.calories_target,
            protein_g=goal.protein_g,
            carbs_g=goal.carbs_g,
            fat_g=goal.fat_g,
            fiber_g=goal.fiber_g,
            water_ml=goal.water_ml,
            calculated_by=goal.calculated_by,
            notes=goal.notes,
            created_at=goal.created_at,
        )
    )
    await db.commit()
    logger.info(
        "Nutrition goal created: user=%s calories=%d", current_user_id, goal.calories_target
    )
    return goal
