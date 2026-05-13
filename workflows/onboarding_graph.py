"""
LangGraph FSM for the onboarding flow.
For Week 1, this is a thin wrapper that delegates to OnboardingAgent's
Redis-backed FSM. The graph structure is here for future migration to
full LangGraph checkpointing when needed.
"""
from agents.onboarding.agent import OnboardingAgent

_agent = OnboardingAgent()


async def run_onboarding(message: dict, user) -> str:
    return await _agent.handle(message, user)
