"""
Pydantic schemas for the chat API – request & response models.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


# ── Enums ──

class Role(str, Enum):
    """Message author role."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


# ── Request Models ──

class ChatMessage(BaseModel):
    """A single message in the conversation."""
    role: Role
    content: str


class ChatRequest(BaseModel):
    """
    Payload sent by the client to /api/chat.
    - `message`:  the user's latest message text
    - `conversation_id`: optional; omit to start a new conversation
    - `project_name`: optional project namespace for RAG retrieval
    - `stream`:   if True (default), response is streamed via SSE
    """
    message: str = Field(..., min_length=1, max_length=10_000)
    conversation_id: Optional[str] = None
    project_name: Optional[str] = None
    stream: bool = True
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=1, le=8192)


# ── Response Models ──

class ChatResponse(BaseModel):
    """Non-streamed completion response."""
    conversation_id: str
    message: ChatMessage
    created_at: datetime
    model: str
    usage: Optional[dict] = None


class ConversationInfo(BaseModel):
    """Summary of a conversation for listing endpoints."""
    conversation_id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class ConversationDetail(BaseModel):
    """Full conversation with all messages."""
    conversation_id: str
    title: str
    messages: List[ChatMessage]
    created_at: datetime
    updated_at: datetime
