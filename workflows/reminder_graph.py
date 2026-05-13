"""
Reminder workflow — dispatching and managing user reminders.
"""
from agents.reminder.agent import reminder_agent


async def run_reminder(message: dict, user) -> str:
    return await reminder_agent.handle(message, user)
