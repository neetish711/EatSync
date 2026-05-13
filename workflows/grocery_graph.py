"""
Grocery cart generation and approval workflow.
"""
from agents.grocery.agent import grocery_agent


async def run_grocery(message: dict, user) -> str:
    return await grocery_agent.handle(message, user)


async def generate_weekly_cart(user) -> None:
    await grocery_agent.generate_cart_for_user(user)
