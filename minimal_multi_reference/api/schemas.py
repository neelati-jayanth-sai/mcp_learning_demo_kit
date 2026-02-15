from __future__ import annotations

from pydantic import BaseModel, Field


class MathRequest(BaseModel):
    a: float
    b: float


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class ComboRequest(BaseModel):
    a: float
    b: float
    text: str = Field(min_length=1, max_length=2000)


class ToolResponse(BaseModel):
    ok: bool
    data: dict
