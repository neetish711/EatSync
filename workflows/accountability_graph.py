"""
Daily accountability check workflow — called by Celery beat at 9:30 PM IST.
"""
from agents.accountability.agent import accountability_agent


async def run_daily_accountability(user_id: str, phone: str, user_name: str) -> None:
    await accountability_agent.run_daily_check(user_id, phone, user_name)
