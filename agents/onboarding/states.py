from typing import TypedDict, Optional, Any


class OnboardingState(TypedDict):
    user_id: str
    wa_phone: str
    current_step: int          # 0-8
    step_data: dict            # data collected in current step
    profile_draft: dict        # accumulated profile across all steps
    next_action: str           # "ask" | "validate" | "save" | "complete"
    validation_errors: list[str]
    retry_count: int
    last_message: str
