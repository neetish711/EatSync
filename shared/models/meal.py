from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from uuid import UUID, uuid4
from enum import Enum


class MealType(str, Enum):
    BREAKFAST = "breakfast"
    MID_MORNING_SNACK = "mid_morning_snack"
    LUNCH = "lunch"
    EVENING_SNACK = "evening_snack"
    DINNER = "dinner"


class FoodItem(BaseModel):
    name: str
    quantity_g: float
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: Optional[float] = None


class MealLog(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    logged_at: datetime = Field(default_factory=datetime.utcnow)
    meal_date: date = Field(default_factory=date.today)
    meal_type: MealType
    food_items: list[FoodItem]
    total_calories: Optional[float] = None
    total_protein_g: Optional[float] = None
    total_carbs_g: Optional[float] = None
    total_fat_g: Optional[float] = None
    source: str = "whatsapp"
    photo_url: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def compute_totals(self) -> None:
        self.total_calories = sum(f.calories for f in self.food_items)
        self.total_protein_g = sum(f.protein_g for f in self.food_items)
        self.total_carbs_g = sum(f.carbs_g for f in self.food_items)
        self.total_fat_g = sum(f.fat_g for f in self.food_items)


class NutritionGoal(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    effective_from: date = Field(default_factory=date.today)
    effective_to: Optional[date] = None
    calories_target: int
    protein_g: float
    carbs_g: Optional[float] = None
    fat_g: Optional[float] = None
    fiber_g: Optional[float] = None
    water_ml: int = 2500
    calculated_by: str = "ai"
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MealLogCreate(BaseModel):
    meal_type: MealType
    food_items: list[FoodItem]
    meal_date: Optional[date] = None
    notes: Optional[str] = None
    source: str = "whatsapp"


class DailyNutritionSummary(BaseModel):
    date: date
    calories_consumed: float = 0
    calories_target: int = 0
    protein_consumed_g: float = 0
    protein_target_g: float = 0
    carbs_consumed_g: float = 0
    fat_consumed_g: float = 0
    meals_logged: int = 0
    water_ml_consumed: int = 0
    adherence_pct: float = 0
