from abc import ABC, abstractmethod
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from shared.config import settings
from services.memory.memory_manager import memory_manager
from shared.utils.whatsapp_formatter import wa_sender


class BaseAgent(ABC):
    def __init__(self) -> None:
        self.llm_fast = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.google_api_key,
            temperature=0.7,
            max_output_tokens=512,
        )
        self.llm_structured = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.1,
            max_tokens=1024,
        )
        self.memory = memory_manager
        self.wa = wa_sender

    @abstractmethod
    async def handle(self, message: dict, user: Any) -> str:
        """Process a message and return response text."""
        pass

    async def send_response(self, phone: str, text: str) -> None:
        await self.wa.send_text(phone, text)

    async def send_buttons(self, phone: str, body: str, buttons: list[dict]) -> None:
        await self.wa.send_buttons(phone, body, buttons)
