from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from uuid import UUID, uuid4


class Message(BaseModel):
    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = {}


class ConversationSession(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    session_start: datetime = Field(default_factory=datetime.utcnow)
    session_end: Optional[datetime] = None
    active_agent: Optional[str] = None
    message_count: int = 0
    context_summary: Optional[str] = None
    metadata: dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WhatsAppWebhookPayload(BaseModel):
    object: str
    entry: list[dict[str, Any]]


class InboundMessage(BaseModel):
    message_id: str
    from_number: str
    timestamp: str
    type: str  # text | interactive | image | audio
    text: Optional[str] = None
    button_payload: Optional[str] = None
    button_title: Optional[str] = None
    list_payload: Optional[str] = None
    image_id: Optional[str] = None
    raw: dict[str, Any] = {}
