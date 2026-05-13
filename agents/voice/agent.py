import uuid
import logging
from datetime import date

from agents.base import BaseAgent
from agents.voice.tools import trigger_voice_call
from shared.db.session import AsyncSessionLocal
import shared.db.repositories.accountability_repo as acc_repo

logger = logging.getLogger(__name__)


class VoiceEscalationAgent(BaseAgent):

    async def escalate(
        self,
        user_id: str,
        phone: str,
        name: str,
        reason: str = "low_adherence",
    ) -> None:
        uid = uuid.UUID(user_id)
        today = date.today()

        async with AsyncSessionLocal() as db:
            record = await acc_repo.get_or_create_record(db, uid, today)

            # Max 2 calls/week guard (simplified: check voice_call_triggered today)
            if record.voice_call_triggered:
                logger.info("Voice call already triggered today for %s", user_id)
                return

            await acc_repo.mark_voice_call_triggered(db, uid, today)
            await db.commit()

        try:
            await trigger_voice_call(user_id, phone, name, reason)
        except Exception as exc:
            logger.error("Voice escalation failed for %s: %s", user_id, exc)

    async def handle(self, message: dict, user) -> str:
        return "Our coach will call you shortly if needed. Stay focused! 💪"


voice_escalation_agent = VoiceEscalationAgent()
voice_agent = voice_escalation_agent
