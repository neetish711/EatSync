import uuid
import logging

from agents.base import BaseAgent
from agents.onboarding.tools import (
    extract_basics,
    extract_metrics,
    extract_schedule,
    extract_preferences,
    save_complete_profile,
    format_profile_summary,
)
from agents.onboarding.prompts import STEP_MESSAGES, DIET_BUTTONS, HEALTH_GOALS_LIST
from services.memory.working_memory import conversation_buffer
from services.memory.user_memory import user_memory_service
from shared.db.session import AsyncSessionLocal
from shared.models.user import OnboardingStatus
import shared.db.repositories.user_repo as user_repo

logger = logging.getLogger(__name__)

DIET_MAP = {
    "veg": "vegetarian",
    "non_veg": "non_vegetarian",
    "vegan": "vegan",
    "jain": "jain",
    "eggetarian": "eggetarian",
    # Accept plain text fallbacks
    "vegetarian": "vegetarian",
    "non-veg": "non_vegetarian",
    "non_vegetarian": "non_vegetarian",
}

GOAL_MAP = {
    "weight_loss": "weight_loss",
    "muscle_gain": "muscle_gain",
    "maintenance": "maintenance",
    "energy": "energy",
}


def _estimate_calories(draft: dict) -> int:
    weight = draft.get("weight_kg") or 70
    height = draft.get("height_cm") or 170
    age = draft.get("age") or 30
    gender = draft.get("gender") or "male"

    if gender == "female":
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age + 5

    tdee = bmr * 1.375  # lightly active default
    goal = ((draft.get("health_goals") or ["maintenance"])[0])

    if goal == "weight_loss":
        return round(tdee - 500)
    elif goal == "muscle_gain":
        return round(tdee + 300)
    return round(tdee)


class OnboardingAgent(BaseAgent):
    async def handle(self, message: dict, user) -> str:
        phone = message["from_number"]
        text = (message.get("text") or "").strip()
        button_payload = (
            message.get("button_payload") or message.get("list_payload") or ""
        )

        # Get or initialise FSM state
        fsm = await conversation_buffer.get_fsm_state(phone) or {
            "step": 0,
            "draft": {},
            "retry": 0,
        }
        step = fsm["step"]
        draft = fsm.get("draft", {})

        response_text: str | None = None

        # ── Step 0: first contact — send greeting and wait for name ──────────
        if step == 0:
            # If we have NO text yet, this is the very first touch — greet them.
            if not text:
                fsm["step"] = 0
                response_text = STEP_MESSAGES[0]
            else:
                # They replied with their name
                name = text.split()[0].capitalize()
                draft["name"] = name
                fsm["step"] = 1
                response_text = STEP_MESSAGES[1].format(name=name)

        # ── Step 1: collect age + city ────────────────────────────────────────
        elif step == 1:
            data = await extract_basics(text)
            if data.get("age"):
                draft["age"] = data["age"]
            if data.get("city"):
                draft["city"] = data["city"]

            if draft.get("age") and draft.get("city"):
                fsm["step"] = 2
                response_text = STEP_MESSAGES[2]
            else:
                fsm["retry"] = fsm.get("retry", 0) + 1
                response_text = (
                    "Could you share your age and city? (e.g., '28, Mumbai')"
                )

        # ── Step 2: collect height + weight ──────────────────────────────────
        elif step == 2:
            data = await extract_metrics(text)
            if data.get("height_cm") and data.get("weight_kg"):
                draft["height_cm"] = float(data["height_cm"])
                draft["weight_kg"] = float(data["weight_kg"])
                fsm["step"] = 3
                fsm["draft"] = draft
                await conversation_buffer.set_fsm_state(phone, fsm)
                await self.wa.send_buttons(phone, STEP_MESSAGES[3], DIET_BUTTONS)
                return "Diet type buttons sent"
            else:
                response_text = (
                    "Please share your height and weight (e.g., '170cm, 72kg')"
                )

        # ── Step 3: diet type via button or text ─────────────────────────────
        elif step == 3:
            selected = (button_payload or text).lower().strip()
            diet = DIET_MAP.get(selected) or DIET_MAP.get(selected[:6])
            if diet:
                draft["diet_type"] = diet
                fsm["step"] = 4
                fsm["draft"] = draft
                await conversation_buffer.set_fsm_state(phone, fsm)
                section = HEALTH_GOALS_LIST
                await self.wa.send_list(
                    phone,
                    STEP_MESSAGES[4],
                    section["button"],
                    section["sections"],
                )
                return "Goals list sent"
            else:
                response_text = "Please tap one of the diet options above 👆"

        # ── Step 4: health goal from list ─────────────────────────────────────
        elif step == 4:
            selected = (button_payload or text).lower().strip()
            goal = GOAL_MAP.get(selected)
            if goal:
                draft["health_goals"] = [goal]
                fsm["step"] = 5
                response_text = STEP_MESSAGES[5]
            else:
                response_text = "Please select your health goal from the list 👆"

        # ── Step 5: schedule ──────────────────────────────────────────────────
        elif step == 5:
            data = await extract_schedule(text)
            draft.update({k: v for k, v in data.items() if v})
            if draft.get("wake_time"):
                fsm["step"] = 6
                response_text = STEP_MESSAGES[6]
            else:
                response_text = (
                    "Please share your wake-up time and work schedule "
                    "(e.g., 'Wake 7am, work 9-7pm, sleep 11pm')"
                )

        # ── Step 6: food preferences ─────────────────────────────────────────
        elif step == 6:
            data = await extract_preferences(text)
            draft["allergies"] = data.get("allergies", [])
            draft["disliked_foods"] = data.get("disliked_foods", [])
            fsm["step"] = 7
            fsm["draft"] = draft
            await conversation_buffer.set_fsm_state(phone, fsm)
            summary = format_profile_summary(draft)
            await self.wa.send_buttons(
                phone,
                f"Here's your profile:\n\n{summary}\n\nDoes this look right?",
                [
                    {"id": "confirm_profile", "title": "✅ Looks Good"},
                    {"id": "restart_profile", "title": "✏️ Edit"},
                ],
            )
            return "Profile confirmation sent"

        # ── Step 7: final confirmation ────────────────────────────────────────
        elif step == 7:
            text_lower = text.lower()
            confirmed = (
                button_payload == "confirm_profile"
                or "yes" in text_lower
                or "good" in text_lower
                or "confirm" in text_lower
            )
            restart = (
                button_payload == "restart_profile"
                or "edit" in text_lower
                or "no" in text_lower
            )

            if confirmed:
                # Persist to DB
                await save_complete_profile(str(user.id), draft)
                # Store long-term memory in Mem0
                await user_memory_service.update_full_profile(str(user.id), draft)
                # Update onboarding status
                async with AsyncSessionLocal() as db:
                    await user_repo.update_onboarding_step(
                        db,
                        uuid.UUID(str(user.id)),
                        8,
                        OnboardingStatus.COMPLETED,
                    )
                    await user_repo.update_display_name(
                        db,
                        uuid.UUID(str(user.id)),
                        draft.get("name", ""),
                    )
                # Clear FSM
                await conversation_buffer.clear_fsm_state(phone)

                calories = _estimate_calories(draft)
                protein = int((draft.get("weight_kg") or 70) * 1.6)
                name = draft.get("name", "there")
                response_text = (
                    f"🎉 Amazing, {name}! You're all set!\n\n"
                    f"📊 *Your Daily Goals:*\n"
                    f"• Calories: ~{calories} kcal\n"
                    f"• Protein: ~{protein}g\n\n"
                    f"I'll send you meal reminders and help you track your nutrition.\n"
                    f"Reply *'log lunch: dal rice bowl'* to log your first meal! 🍛"
                )

            elif restart:
                await conversation_buffer.clear_fsm_state(phone)
                new_state = {"step": 0, "draft": {}, "retry": 0}
                await conversation_buffer.set_fsm_state(phone, new_state)
                greeting = STEP_MESSAGES[0]
                await self.wa.send_text(phone, greeting)
                return greeting

            else:
                response_text = "Please tap ✅ Looks Good or ✏️ Edit"

        # ── Save FSM state and dispatch text response ─────────────────────────
        if response_text:
            fsm["draft"] = draft
            await conversation_buffer.set_fsm_state(phone, fsm)
            await self.wa.send_text(phone, response_text)

        return response_text or ""


onboarding_agent = OnboardingAgent()
