import logging
from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.api.dependencies import get_current_user_id
from shared.db.session import get_db
from shared.db.tables import adherence_records_table, meal_logs_table

logger = logging.getLogger(__name__)

router = APIRouter()

_PERIOD_DAYS = {"7d": 7, "30d": 30, "90d": 90}


class AdherenceRecord(BaseModel):
    record_date: date
    adherence_score: float
    meals_logged: int
    calories_consumed: float
    calories_target: float
    notes: str = ""


class AnalyticsSummary(BaseModel):
    period_days: int
    avg_adherence_pct: float
    current_streak_days: int
    total_meals_logged: int
    best_day: date | None
    worst_day: date | None


class NutritionTrendPoint(BaseModel):
    trend_date: date
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float


def _parse_period(period: str) -> int:
    days = _PERIOD_DAYS.get(period)
    if days is None:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid period '{period}'. Use one of: {', '.join(_PERIOD_DAYS)}",
        )
    return days


@router.get("/analytics/adherence")
async def get_adherence(
    period: str = Query(default="7d", description="7d | 30d | 90d"),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[AdherenceRecord]:
    """Return daily adherence records for the given period, newest first."""
    days = _parse_period(period)
    start_date = date.today() - timedelta(days=days - 1)

    rows = (
        await db.execute(
            select(adherence_records_table)
            .where(
                adherence_records_table.c.user_id == UUID(current_user_id),
                adherence_records_table.c.record_date >= start_date,
            )
            .order_by(adherence_records_table.c.record_date.desc())
        )
    ).mappings().all()

    return [AdherenceRecord(**row) for row in rows]


@router.get("/analytics/summary")
async def get_summary(
    period: str = Query(default="7d", description="7d | 30d | 90d"),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AnalyticsSummary:
    """Return high-level analytics: average adherence, streak, totals, best/worst days."""
    days = _parse_period(period)
    start_date = date.today() - timedelta(days=days - 1)
    user_uuid = UUID(current_user_id)

    rows = (
        await db.execute(
            select(adherence_records_table)
            .where(
                adherence_records_table.c.user_id == user_uuid,
                adherence_records_table.c.record_date >= start_date,
            )
            .order_by(adherence_records_table.c.record_date.desc())
        )
    ).mappings().all()

    total_meals = (
        await db.execute(
            select(func.count(meal_logs_table.c.id)).where(
                meal_logs_table.c.user_id == user_uuid,
                meal_logs_table.c.meal_date >= start_date,
            )
        )
    ).scalar() or 0

    if not rows:
        return AnalyticsSummary(
            period_days=days,
            avg_adherence_pct=0.0,
            current_streak_days=0,
            total_meals_logged=int(total_meals),
            best_day=None,
            worst_day=None,
        )

    scores = [r["adherence_score"] for r in rows]
    avg_adherence = round(sum(scores) / len(scores), 1)

    # Best and worst days by adherence score
    best_row = max(rows, key=lambda r: r["adherence_score"])
    worst_row = min(rows, key=lambda r: r["adherence_score"])

    # Streak: consecutive days from today backwards with adherence >= 80%
    streak = 0
    today = date.today()
    record_by_date = {r["record_date"]: r["adherence_score"] for r in rows}
    check_date = today
    while True:
        score = record_by_date.get(check_date)
        if score is None or score < 80.0:
            break
        streak += 1
        check_date -= timedelta(days=1)

    return AnalyticsSummary(
        period_days=days,
        avg_adherence_pct=avg_adherence,
        current_streak_days=streak,
        total_meals_logged=int(total_meals),
        best_day=best_row["record_date"],
        worst_day=worst_row["record_date"],
    )


@router.get("/analytics/nutrition-trend")
async def get_nutrition_trend(
    period: str = Query(default="7d", description="7d | 30d | 90d"),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[NutritionTrendPoint]:
    """Return daily calorie and macro totals for the period, aggregated from meal logs.

    Each point represents one calendar day. Days with no logs are omitted.
    """
    days = _parse_period(period)
    start_date = date.today() - timedelta(days=days - 1)
    user_uuid = UUID(current_user_id)

    rows = (
        await db.execute(
            select(
                meal_logs_table.c.meal_date,
                func.sum(meal_logs_table.c.total_calories).label("calories"),
                func.sum(meal_logs_table.c.total_protein_g).label("protein_g"),
                func.sum(meal_logs_table.c.total_carbs_g).label("carbs_g"),
                func.sum(meal_logs_table.c.total_fat_g).label("fat_g"),
            )
            .where(
                meal_logs_table.c.user_id == user_uuid,
                meal_logs_table.c.meal_date >= start_date,
            )
            .group_by(meal_logs_table.c.meal_date)
            .order_by(meal_logs_table.c.meal_date.desc())
        )
    ).mappings().all()

    return [
        NutritionTrendPoint(
            trend_date=row["meal_date"],
            calories=round(row["calories"] or 0, 1),
            protein_g=round(row["protein_g"] or 0, 1),
            carbs_g=round(row["carbs_g"] or 0, 1),
            fat_g=round(row["fat_g"] or 0, 1),
        )
        for row in rows
    ]
