from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class Expense(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: float
    category: str
    description: str = ""
    expense_date: date
    created_at: datetime


class ExpenseFilter(BaseModel):
    start_date: Optional[date] = Field(default=None)
    end_date: Optional[date] = Field(default=None)
    category: Optional[str] = Field(default=None, min_length=1, max_length=64)


class ExpenseSummary(BaseModel):
    total_amount: float
    expense_count: int
    by_category: dict[str, float]
