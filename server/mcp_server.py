from __future__ import annotations

import logging
import os
from datetime import date
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastmcp import FastMCP

from database.db import init_db
from database.models import ExpenseFilter
from database.repository import ExpenseRepository
from server.schemas import (
    AddExpenseInput,
    DeleteExpenseInput,
    SummarizeExpenseInput,
    ViewExpenseInput,
)

load_dotenv()
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
_logger = logging.getLogger("expense_mcp_server")

DB_PATH = os.getenv("EXPENSE_DB_PATH", str(Path("data/expenses.db")))
SERVER_HOST = os.getenv("MCP_HOST", "127.0.0.1")
SERVER_PORT = int(os.getenv("MCP_PORT", "8001"))

repo = ExpenseRepository(DB_PATH)
mcp = FastMCP(
    name="expense-manager",
    instructions=(
        "Use these tools to manage personal and team expenses. "
        "All responses are structured JSON objects with consistent envelope keys."
    ),
)


def _ok(message: str, data: Any | None = None) -> dict[str, Any]:
    return {"ok": True, "message": message, "data": data or {}}


def _error(message: str, code: str = "validation_error") -> dict[str, Any]:
    return {"ok": False, "error": {"code": code, "message": message}}


def _validate_date_range(start_date: date | None, end_date: date | None) -> None:
    if start_date and end_date and start_date > end_date:
        raise ValueError("start_date cannot be after end_date")


@mcp.tool(description="Add a new expense item.")
async def add_expense(
    amount: float,
    category: str,
    expense_date: str,
    description: str = "",
) -> dict[str, Any]:
    try:
        payload = AddExpenseInput(
            amount=amount,
            category=category,
            expense_date=expense_date,
            description=description,
        )
        created = await repo.add_expense(
            amount=payload.amount,
            category=payload.category,
            expense_date=payload.expense_date,
            description=payload.description,
        )
        return _ok("Expense added", data={"expense": created.model_dump(mode="json")})
    except Exception as exc:
        _logger.exception("add_expense failed")
        return _error(str(exc), code="add_failed")


@mcp.tool(description="List expenses and filter by date range or category.")
async def view_expenses(
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    try:
        payload = ViewExpenseInput(
            start_date=start_date,
            end_date=end_date,
            category=category,
            limit=limit,
            offset=offset,
        )
        _validate_date_range(payload.start_date, payload.end_date)

        items = await repo.list_expenses(
            filters=ExpenseFilter(
                start_date=payload.start_date,
                end_date=payload.end_date,
                category=payload.category,
            ),
            limit=payload.limit,
            offset=payload.offset,
        )
        return _ok(
            "Expenses fetched",
            data={
                "count": len(items),
                "expenses": [expense.model_dump(mode="json") for expense in items],
            },
        )
    except Exception as exc:
        _logger.exception("view_expenses failed")
        return _error(str(exc), code="query_failed")


@mcp.tool(description="Delete an expense by id.")
async def delete_expense(expense_id: int) -> dict[str, Any]:
    try:
        payload = DeleteExpenseInput(expense_id=expense_id)
        deleted = await repo.delete_expense(payload.expense_id)
        if not deleted:
            return _error(f"Expense {payload.expense_id} not found", code="not_found")
        return _ok("Expense deleted", data={"expense_id": payload.expense_id})
    except Exception as exc:
        _logger.exception("delete_expense failed")
        return _error(str(exc), code="delete_failed")


@mcp.tool(description="Summarize total expenses and category totals.")
async def summarize_expenses(
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    try:
        payload = SummarizeExpenseInput(
            start_date=start_date,
            end_date=end_date,
            category=category,
        )
        _validate_date_range(payload.start_date, payload.end_date)

        summary = await repo.summarize(
            filters=ExpenseFilter(
                start_date=payload.start_date,
                end_date=payload.end_date,
                category=payload.category,
            )
        )
        return _ok("Summary ready", data=summary.model_dump(mode="json"))
    except Exception as exc:
        _logger.exception("summarize_expenses failed")
        return _error(str(exc), code="summary_failed")


async def _startup() -> None:
    await init_db(DB_PATH)
    _logger.info("Expense MCP server ready on %s", DB_PATH)


def main() -> None:
    import asyncio

    asyncio.run(_startup())
    mcp.run(
        transport="streamable-http",
        host=SERVER_HOST,
        port=SERVER_PORT,
        path="/mcp",
        json_response=True,
    )


if __name__ == "__main__":
    main()
