from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum


class OnboardingStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class DietType(str, Enum):
    VEGETARIAN = "vegetarian"
    NON_VEGETARIAN = "non_vegetarian"
    VEGAN = "vegan"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"


class ActivityLevel(str, Enum):
    SEDENTARY = "sedentary"
    LIGHTLY_ACTIVE = "lightly_active"
    MODERATELY_ACTIVE = "moderately_active"
    VERY_ACTIVE = "very_active"


class User(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    wa_phone_number: str
    display_name: Optional[str] = None
    email: Optional[str] = None
    timezone: str = "Asia/Kolkata"
    onboarding_status: OnboardingStatus = OnboardingStatus.NOT_STARTED
    onboarding_step: int = 0
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UserProfile(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    age: Optional[int] = None
    gender: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: Optional[ActivityLevel] = None
    health_goals: list[str] = []
    medical_conditions: list[str] = []
    work_start_time: Optional[str] = None  # "09:00"
    work_end_time: Optional[str] = None    # "18:00"
    wake_time: Optional[str] = None        # "06:30"
    sleep_time: Optional[str] = None       # "23:00"
    city: Optional[str] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UserPreferences(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    diet_type: DietType = DietType.VEGETARIAN
    cuisine_preferences: list[str] = []
    allergies: list[str] = []
    disliked_foods: list[str] = []
    liked_foods: list[str] = []
    meal_count: int = 3
    budget_weekly_inr: Optional[float] = None
    instamart_address_id: Optional[str] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UserCreate(BaseModel):
    wa_phone_number: str
    display_name: Optional[str] = None


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    email: Optional[str] = None


class UserProfileUpdate(BaseModel):
    age: Optional[int] = None
    gender: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: Optional[ActivityLevel] = None
    health_goals: Optional[list[str]] = None
    medical_conditions: Optional[list[str]] = None
    work_start_time: Optional[str] = None
    work_end_time: Optional[str] = None
    wake_time: Optional[str] = None
    sleep_time: Optional[str] = None
    city: Optional[str] = None


class UserPreferencesUpdate(BaseModel):
    diet_type: Optional[DietType] = None
    cuisine_preferences: Optional[list[str]] = None
    allergies: Optional[list[str]] = None
    disliked_foods: Optional[list[str]] = None
    liked_foods: Optional[list[str]] = None
    meal_count: Optional[int] = None
    budget_weekly_inr: Optional[float] = None
