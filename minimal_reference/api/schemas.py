from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AddRequest(BaseModel):
    a: float
    b: float


class ToolResponse(BaseModel):
    ok: bool
    data: dict


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
