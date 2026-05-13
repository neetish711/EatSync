import uuid
import logging
from datetime import date

from agents.base import BaseAgent
from agents.accountability.tools import calculate_adherence_score, should_escalate_to_voice
from agents.accountability.prompts import NUDGE_SYSTEM_PROMPT, NUDGE_PROMPT
from shared.db.session import AsyncSessionLocal
from services.memory.semantic_memory import semantic_memory
import shared.db.repositories.accountability_repo as acc_repo

logger = logging.getLogger(__name__)


class AccountabilityAgent(BaseAgent):

    async def run_daily_check(
        self,
        user_id: str,
        phone: str,
        user_name: str,
    ) -> None:
        """
        Called by the Celery daily-check task.
        Scores today's adherence, persists it, and triggers nudge/voice if needed.
        """
        uid = uuid.UUID(user_id)
        today = date.today()

        async with AsyncSessionLocal() as db:
            record_orm = await acc_repo.get_or_create_record(db, uid, today)
            record = {
                "meals_planned": record_orm.meals_planned,
                "meals_logged": record_orm.meals_logged,
                "calorie_target": record_orm.calorie_target,
                "calories_consumed": record_orm.calories_consumed,
                "protein_target_g": record_orm.protein_target_g,
                "protein_consumed_g": record_orm.protein_consumed_g,
                "reminders_sent": record_orm.reminders_sent,
                "reminders_responded": record_orm.reminders_responded,
                "nudge_sent": record_orm.nudge_sent,
                "snooze_count": 0,
            }

            score = calculate_adherence_score(record)

            recent_orms = await acc_repo.get_recent_records(db, uid, days=7)
            recent_scores = [
                float(r.adherence_score or 50) for r in recent_orms
            ]
            streak = self._calculate_streak(recent_scores)

            await acc_repo.update_score(db, uid, today, score, streak)
            await db.commit()

        # Store adherence event in Qdrant semantic memory
        try:
            await semantic_memory.store_adherence_event(
                user_id=user_id,
                event_date=str(today),
                event_type="daily_check",
                adherence_score=score,
                context=f"Score:{score} Streak:{streak}d",
            )
        except Exception as exc:
            logger.warning("Semantic adherence store failed: %s", exc)

        # Nudge if below threshold and not already sent today
        if score < 70 and not record.get("nudge_sent"):
            await self._send_nudge(
                user_id, phone, user_name, score, streak, record
            )

        # Voice escalation check
        snooze_count = record.get("snooze_count", 0)
        if should_escalate_to_voice(recent_scores, snooze_count):
            try:
                from workers.tasks.voice_tasks import trigger_escalation_call  # type: ignore
                trigger_escalation_call.delay(user_id, phone, user_name)
            except ImportError:
                logger.warning("voice_tasks worker not available yet")

    async def _send_nudge(
        self,
        user_id: str,
        phone: str,
        name: str,
        score: float,
        streak: int,
        record: dict,
    ) -> None:
        missed_meals = (record.get("meals_planned") or 3) - (record.get("meals_logged") or 0)
        prompt = NUDGE_PROMPT.format(
            name=name,
            adherence_score=score,
            missed_meals=missed_meals,
            streak_days=streak,
        )
        resp = await self.llm_fast.ainvoke(
            [
                {"role": "system", "content": NUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ]
        )
        nudge_text = resp.content.strip()
        await self.wa.send_text(phone, nudge_text)

        uid = uuid.UUID(user_id)
        today = date.today()
        async with AsyncSessionLocal() as db:
            await acc_repo.mark_nudge_sent(db, uid, today)
            await db.commit()

    async def handle(self, message: dict, user) -> str:
        text = (message.get("text") or "").lower()
        if any(kw in text for kw in ["progress", "streak", "score", "adherence"]):
            uid = uuid.UUID(str(user.id))
            async with AsyncSessionLocal() as db:
                records = await acc_repo.get_recent_records(db, uid, days=7)

            scores = [float(r.adherence_score or 0) for r in records]
            avg_score = sum(scores) / max(len(scores), 1)
            streak = self._calculate_streak(scores)
            days_with_logs = len([r for r in records if (r.meals_logged or 0) > 0])

            return (
                f"📊 *Your Week in Review*\n"
                f"• 7-day avg: {avg_score:.0f}%\n"
                f"• Current streak: {streak} days 🔥\n"
                f"• Days logged: {days_with_logs}/7\n\n"
                f"Keep going! Reply *'today'* for today's summary."
            )
        return "Reply *'progress'* to see your weekly stats 📊"

    def _calculate_streak(self, scores: list[float]) -> int:
        """Count consecutive days from most recent where score >= 50."""
        streak = 0
        for score in reversed(scores):
            if score >= 50:
                streak += 1
            else:
                break
        return streak


accountability_agent = AccountabilityAgent()
