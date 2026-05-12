from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum


class ReminderType(str, Enum):
    MEAL_BREAKFAST = "meal_breakfast"
    MEAL_LUNCH = "meal_lunch"
    MEAL_DINNER = "meal_dinner"
    MID_MORNING_SNACK = "mid_morning_snack"
    EVENING_SNACK = "evening_snack"
    HYDRATION = "hydration"
    WORKOUT = "workout"
    MEDICATION = "medication"


class ReminderSchedule(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    reminder_type: ReminderType
    scheduled_time: str  # "13:00"
    days_of_week: list[int]  # [1,2,3,4,5] Monday=1
    is_active: bool = True
    snooze_count: int = 0
    last_sent_at: Optional[datetime] = None
    escalate_after_minutes: int = 30
    celery_task_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ReminderCreate(BaseModel):
    reminder_type: ReminderType
    scheduled_time: str
    days_of_week: list[int]
    escalate_after_minutes: int = 30
