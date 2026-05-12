from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from uuid import UUID, uuid4


class AdherenceRecord(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    record_date: date = Field(default_factory=date.today)
    meals_planned: int = 0
    meals_logged: int = 0
    calorie_target: Optional[int] = None
    calories_consumed: Optional[float] = None
    protein_target_g: Optional[float] = None
    protein_consumed_g: Optional[float] = None
    reminders_sent: int = 0
    reminders_responded: int = 0
    adherence_score: Optional[float] = None
    streak_days: int = 0
    nudge_sent: bool = False
    voice_call_triggered: bool = False
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WeeklyReport(BaseModel):
    user_id: UUID
    week_start: date
    week_end: date
    avg_adherence_score: float
    total_meals_logged: int
    total_meals_planned: int
    best_day: Optional[date] = None
    worst_day: Optional[date] = None
    streak_days: int
    voice_calls_triggered: int
    summary_text: str
