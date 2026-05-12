import json
import re
import uuid
from datetime import date

from langchain_openai import ChatOpenAI

from shared.config import settings
from shared.db.session import AsyncSessionLocal
from shared.models.user import OnboardingStatus
import shared.db.repositories.user_repo as user_repo
from agents.onboarding.prompts import (
    EXTRACT_BASICS_PROMPT,
    EXTRACT_METRICS_PROMPT,
    EXTRACT_SCHEDULE_PROMPT,
    EXTRACT_PREFERENCES_PROMPT,
)

_llm = ChatOpenAI(
    model=settings.openai_model,
    api_key=settings.openai_api_key,
    temperature=0.0,
)


async def extract_basics(message: str) -> dict:
    prompt = EXTRACT_BASICS_PROMPT.format(message=message)
    resp = await _llm.ainvoke(prompt)
    try:
        raw = resp.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:
        age_match = re.search(r"\b(\d{2})\b", message)
        return {
            "age": int(age_match.group(1)) if age_match else None,
            "city": None,
        }


async def extract_metrics(message: str) -> dict:
    prompt = EXTRACT_METRICS_PROMPT.format(message=message)
    resp = await _llm.ainvoke(prompt)
    try:
        raw = resp.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:
        h = re.search(r"(\d{2,3})\s*cm", message, re.IGNORECASE)
        w = re.search(r"(\d{2,3})\s*kg", message, re.IGNORECASE)
        return {
            "height_cm": float(h.group(1)) if h else None,
            "weight_kg": float(w.group(1)) if w else None,
        }


async def extract_schedule(message: str) -> dict:
    prompt = EXTRACT_SCHEDULE_PROMPT.format(message=message)
    resp = await _llm.ainvoke(prompt)
    try:
        raw = resp.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:
        return {
            "wake_time": None,
            "work_start_time": None,
            "work_end_time": None,
            "sleep_time": None,
        }


async def extract_preferences(message: str) -> dict:
    prompt = EXTRACT_PREFERENCES_PROMPT.format(message=message)
    resp = await _llm.ainvoke(prompt)
    try:
        raw = resp.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:
        return {"allergies": [], "disliked_foods": []}


async def save_complete_profile(user_id: str, profile_draft: dict) -> None:
    """
    Persist the completed onboarding profile data into UserProfileORM and
    UserPreferencesORM via the existing user_repo module-level functions.
    """
    uid = uuid.UUID(user_id)

    from shared.db.orm_models import UserProfileORM, UserPreferencesORM
    from sqlalchemy import select, update
    from datetime import datetime

    async with AsyncSessionLocal() as db:
        # Upsert UserProfileORM
        result = await db.execute(
            select(UserProfileORM).where(UserProfileORM.user_id == uid)
        )
        profile_orm = result.scalar_one_or_none()
        if profile_orm is None:
            profile_orm = UserProfileORM(user_id=uid)
            db.add(profile_orm)

        profile_orm.age = profile_draft.get("age")
        profile_orm.gender = profile_draft.get("gender")
        profile_orm.height_cm = profile_draft.get("height_cm")
        profile_orm.weight_kg = profile_draft.get("weight_kg")
        profile_orm.city = profile_draft.get("city")
        profile_orm.health_goals = profile_draft.get("health_goals", [])
        profile_orm.wake_time = profile_draft.get("wake_time")
        profile_orm.work_start_time = profile_draft.get("work_start_time")
        profile_orm.work_end_time = profile_draft.get("work_end_time")
        profile_orm.sleep_time = profile_draft.get("sleep_time")
        profile_orm.activity_level = profile_draft.get("activity_level", "lightly_active")

        # Upsert UserPreferencesORM
        result2 = await db.execute(
            select(UserPreferencesORM).where(UserPreferencesORM.user_id == uid)
        )
        prefs_orm = result2.scalar_one_or_none()
        if prefs_orm is None:
            prefs_orm = UserPreferencesORM(user_id=uid)
            db.add(prefs_orm)

        prefs_orm.diet_type = profile_draft.get("diet_type", "vegetarian")
        prefs_orm.allergies = profile_draft.get("allergies", [])
        prefs_orm.disliked_foods = profile_draft.get("disliked_foods", [])

        await db.commit()


def format_profile_summary(draft: dict) -> str:
    goals_raw = draft.get("health_goals", [])
    goals_display = ", ".join(g.replace("_", " ").title() for g in goals_raw[:2]) or "?"
    allergies_display = ", ".join(draft.get("allergies", [])) or "None"
    diet_display = (draft.get("diet_type") or "?").replace("_", "-").title()

    lines = [
        f"👤 *{draft.get('name', 'You')}*, {draft.get('age', '?')} yrs, {draft.get('city', '?')}",
        f"🥗 Diet: {diet_display}",
        f"🎯 Goals: {goals_display}",
        f"⏰ Wake: {draft.get('wake_time', '?')} | Work: {draft.get('work_start_time', '?')}-{draft.get('work_end_time', '?')}",
        f"🚫 Allergies: {allergies_display}",
    ]
    return "\n".join(lines)
