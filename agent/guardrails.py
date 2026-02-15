from __future__ import annotations

from datetime import date
from typing import Any

ALLOWED_TOOL_NAMES = {
    "add_expense",
    "view_expenses",
    "delete_expense",
    "summarize_expenses",
}


def ensure_allowed_tool(tool_name: str) -> None:
    if tool_name not in ALLOWED_TOOL_NAMES:
        raise ValueError(f"Tool '{tool_name}' is not allowed")


def normalize_add_args(args: dict[str, Any]) -> dict[str, Any]:
    amount = float(args["amount"])
    if amount <= 0:
        raise ValueError("amount must be greater than 0")

    category = str(args["category"]).strip()
    if not category:
        raise ValueError("category is required")

    expense_date = str(args["expense_date"])
    date.fromisoformat(expense_date)

    description = str(args.get("description", "")).strip()
    return {
        "amount": round(amount, 2),
        "category": category,
        "expense_date": expense_date,
        "description": description,
    }


def normalize_filter_args(args: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}

    start_date = args.get("start_date")
    end_date = args.get("end_date")
    category = args.get("category")
    limit = args.get("limit")
    offset = args.get("offset")

    if start_date:
        date.fromisoformat(str(start_date))
        normalized["start_date"] = str(start_date)
    if end_date:
        date.fromisoformat(str(end_date))
        normalized["end_date"] = str(end_date)
    if category:
        normalized["category"] = str(category).strip()

    if limit is not None:
        limit_int = int(limit)
        if limit_int < 1 or limit_int > 500:
            raise ValueError("limit must be between 1 and 500")
        normalized["limit"] = limit_int

    if offset is not None:
        offset_int = int(offset)
        if offset_int < 0:
            raise ValueError("offset must be >= 0")
        normalized["offset"] = offset_int

    if "start_date" in normalized and "end_date" in normalized:
        if normalized["start_date"] > normalized["end_date"]:
            raise ValueError("start_date cannot be later than end_date")

    return normalized


def normalize_delete_args(args: dict[str, Any]) -> dict[str, Any]:
    expense_id = int(args["expense_id"])
    if expense_id <= 0:
        raise ValueError("expense_id must be > 0")
    return {"expense_id": expense_id}
