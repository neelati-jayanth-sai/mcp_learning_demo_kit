from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel, Field

from agent.guardrails import normalize_add_args, normalize_delete_args, normalize_filter_args
from client.mcp_client import MCPHttpClient


class AddExpenseArgs(BaseModel):
    amount: float = Field(gt=0)
    category: str = Field(min_length=1, max_length=64)
    expense_date: str = Field(description="ISO date in YYYY-MM-DD")
    description: str = Field(default="")


class ViewExpenseArgs(BaseModel):
    start_date: str | None = Field(default=None, description="YYYY-MM-DD")
    end_date: str | None = Field(default=None, description="YYYY-MM-DD")
    category: str | None = None
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class DeleteExpenseArgs(BaseModel):
    expense_id: int = Field(gt=0)


class SummaryExpenseArgs(BaseModel):
    start_date: str | None = Field(default=None, description="YYYY-MM-DD")
    end_date: str | None = Field(default=None, description="YYYY-MM-DD")
    category: str | None = None


def build_tools(mcp_client: MCPHttpClient) -> list[BaseTool]:
    async def invoke(tool_name: str, args: dict[str, Any]) -> str:
        result = await mcp_client.call_tool(tool_name, args)
        return json.dumps(result)

    @tool("add_expense", args_schema=AddExpenseArgs)
    async def add_expense_tool(
        amount: float,
        category: str,
        expense_date: str,
        description: str = "",
    ) -> str:
        """Add a new expense entry."""
        args = normalize_add_args(
            {
                "amount": amount,
                "category": category,
                "expense_date": expense_date,
                "description": description,
            }
        )
        return await invoke("add_expense", args)

    @tool("view_expenses", args_schema=ViewExpenseArgs)
    async def view_expenses_tool(
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> str:
        """View expenses with optional filters and pagination."""
        args = normalize_filter_args(
            {
                "start_date": start_date,
                "end_date": end_date,
                "category": category,
                "limit": limit,
                "offset": offset,
            }
        )
        return await invoke("view_expenses", args)

    @tool("delete_expense", args_schema=DeleteExpenseArgs)
    async def delete_expense_tool(expense_id: int) -> str:
        """Delete an expense by its id."""
        args = normalize_delete_args({"expense_id": expense_id})
        return await invoke("delete_expense", args)

    @tool("summarize_expenses", args_schema=SummaryExpenseArgs)
    async def summarize_expenses_tool(
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
    ) -> str:
        """Summarize expenses with optional date/category filters."""
        args = normalize_filter_args(
            {
                "start_date": start_date,
                "end_date": end_date,
                "category": category,
            }
        )
        return await invoke("summarize_expenses", args)

    return [
        add_expense_tool,
        view_expenses_tool,
        delete_expense_tool,
        summarize_expenses_tool,
    ]


def parse_tool_output(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return {"ok": True, "message": raw, "data": {}}
    return {"ok": False, "error": {"code": "tool_parse_error", "message": "Unable to parse tool output"}}
