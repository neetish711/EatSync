from typing import TypedDict


class VoiceEscalationState(TypedDict):
    user_id: str
    wa_phone: str
    user_name: str
    trigger_reason: str
    call_sid: str | None
    call_status: str
    pre_call_message_sent: bool
