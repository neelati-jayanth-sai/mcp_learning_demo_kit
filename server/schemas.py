from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class AddExpenseInput(BaseModel):
    amount: float = Field(gt=0)
    category: str = Field(min_length=1, max_length=64)
    expense_date: date
    description: str = Field(default="", max_length=300)


class ViewExpenseInput(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=64)
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class DeleteExpenseInput(BaseModel):
    expense_id: int = Field(gt=0)


class SummarizeExpenseInput(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=64)
