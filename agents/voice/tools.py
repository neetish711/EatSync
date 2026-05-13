import logging
from datetime import datetime

import pytz

from agents.voice.exotel_client import make_call
from shared.utils.whatsapp_formatter import wa_sender

logger = logging.getLogger(__name__)
IST = pytz.timezone("Asia/Kolkata")

EXOTEL_CALL_FLOW_ID = "eatsync_nudge"  # Configure in Exotel dashboard


def is_call_window_open() -> bool:
    """Only call between 9 AM and 8 PM IST."""
    now_ist = datetime.now(IST)
    return 9 <= now_ist.hour < 20


async def send_pre_call_whatsapp(phone: str, name: str, reason: str) -> None:
    reasons = {
        "ignored_reminders": "you've missed several meal reminders",
        "low_adherence": "your nutrition adherence has been low for a couple days",
        "no_logs": "you haven't logged any meals today",
    }
    reason_text = reasons.get(reason, "your nutrition tracking needs attention")
    msg = (
        f"Hi {name}! 👋 I noticed {reason_text}. "
        f"Our accountability coach is about to give you a quick call. "
        f"Just 2 minutes to get back on track! 💪"
    )
    await wa_sender.send_text(phone, msg)


async def trigger_voice_call(user_id: str, phone: str, name: str, reason: str) -> dict:
    if not is_call_window_open():
        logger.info("Outside call window — skipping voice escalation for %s", user_id)
        return {"status": "skipped", "reason": "outside_call_window"}

    await send_pre_call_whatsapp(phone, name, reason)
    result = await make_call(
        to_phone=phone,
        from_phone=phone,
        call_flow_id=EXOTEL_CALL_FLOW_ID,
    )
    logger.info("Voice escalation triggered for user %s: %s", user_id, result)
    return result
