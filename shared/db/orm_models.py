import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.session import Base


class UserORM(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    wa_phone_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    onboarding_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="not_started"
    )
    onboarding_step: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    profile: Mapped["UserProfileORM | None"] = relationship(
        "UserProfileORM", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    preferences: Mapped["UserPreferencesORM | None"] = relationship(
        "UserPreferencesORM", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    nutrition_goals: Mapped[list["NutritionGoalORM"]] = relationship(
        "NutritionGoalORM", back_populates="user", cascade="all, delete-orphan"
    )
    meal_logs: Mapped[list["MealLogORM"]] = relationship(
        "MealLogORM", back_populates="user", cascade="all, delete-orphan"
    )
    reminder_schedules: Mapped[list["ReminderScheduleORM"]] = relationship(
        "ReminderScheduleORM", back_populates="user", cascade="all, delete-orphan"
    )
    accountability_records: Mapped[list["AccountabilityRecordORM"]] = relationship(
        "AccountabilityRecordORM", back_populates="user", cascade="all, delete-orphan"
    )
    grocery_carts: Mapped[list["GroceryCartORM"]] = relationship(
        "GroceryCartORM", back_populates="user", cascade="all, delete-orphan"
    )
    conversation_sessions: Mapped[list["ConversationSessionORM"]] = relationship(
        "ConversationSessionORM", back_populates="user", cascade="all, delete-orphan"
    )
    memory_records: Mapped[list["MemoryRecordORM"]] = relationship(
        "MemoryRecordORM", back_populates="user", cascade="all, delete-orphan"
    )


class UserProfileORM(Base):
    __tablename__ = "user_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(32), nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    activity_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    health_goals: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    medical_conditions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    work_start_time: Mapped[str | None] = mapped_column(String(8), nullable=True)
    work_end_time: Mapped[str | None] = mapped_column(String(8), nullable=True)
    wake_time: Mapped[str | None] = mapped_column(String(8), nullable=True)
    sleep_time: Mapped[str | None] = mapped_column(String(8), nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="profile")


class UserPreferencesORM(Base):
    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    diet_type: Mapped[str] = mapped_column(String(32), nullable=False, default="vegetarian")
    cuisine_preferences: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    allergies: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    disliked_foods: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    liked_foods: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    meal_count: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    budget_weekly_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    instamart_address_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="preferences")


class NutritionGoalORM(Base):
    __tablename__ = "nutrition_goals"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    calories_target: Mapped[int] = mapped_column(Integer, nullable=False)
    protein_g: Mapped[float] = mapped_column(Float, nullable=False)
    carbs_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    fat_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    fiber_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    water_ml: Mapped[int] = mapped_column(Integer, nullable=False, default=2500)
    calculated_by: Mapped[str] = mapped_column(String(32), nullable=False, default="ai")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="nutrition_goals")


class MealLogORM(Base):
    __tablename__ = "meal_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    logged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    meal_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    meal_type: Mapped[str] = mapped_column(String(32), nullable=False)
    food_items: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    total_calories: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_protein_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_carbs_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_fat_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="whatsapp")
    photo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="meal_logs")


class ReminderScheduleORM(Base):
    __tablename__ = "reminder_schedules"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reminder_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scheduled_time: Mapped[str] = mapped_column(String(8), nullable=False)
    days_of_week: Mapped[list[int]] = mapped_column(JSONB, nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    snooze_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    escalate_after_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="reminder_schedules")


class AccountabilityRecordORM(Base):
    __tablename__ = "accountability_records"
    __table_args__ = (UniqueConstraint("user_id", "record_date", name="uq_accountability_user_date"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    meals_planned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    meals_logged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    calorie_target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    calories_consumed: Mapped[float | None] = mapped_column(Float, nullable=True)
    protein_target_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    protein_consumed_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    reminders_sent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reminders_responded: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    adherence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    streak_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    nudge_sent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    voice_call_triggered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="accountability_records")


class GroceryCartORM(Base):
    __tablename__ = "grocery_carts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    week_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    items: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    total_items: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimated_cost_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    approval_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_to_instamart_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    instamart_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="grocery_carts")


class ConversationSessionORM(Base):
    __tablename__ = "conversation_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    session_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active_agent: Mapped[str | None] = mapped_column(String(64), nullable=True)
    message_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    context_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    session_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="conversation_sessions")


class MemoryRecordORM(Base):
    __tablename__ = "memory_records"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    memory_type: Mapped[str] = mapped_column(String(64), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="conversation")
    importance_score: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    record_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["UserORM"] = relationship("UserORM", back_populates="memory_records")
