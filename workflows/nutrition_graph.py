"""
LangGraph-backed nutrition agent workflow.
Handles meal logging, macro queries, and meal suggestions.
"""
from agents.nutrition.agent import nutrition_agent


async def run_nutrition(message: dict, user) -> str:
    return await nutrition_agent.handle(message, user)
