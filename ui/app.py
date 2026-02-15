from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from requests import RequestException
from requests.exceptions import ConnectionError as RequestsConnectionError
from dotenv import load_dotenv
from nicegui import ui

load_dotenv()

CLIENT_API_URL = os.getenv("CLIENT_API_URL", "http://127.0.0.1:8000")
STYLE_PATH = Path(__file__).with_name("style.css")

ui.add_head_html(
    """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Sora:wght@400;500;600;700&family=Manrope:wght@500;600;700&display=swap" rel="stylesheet">
    """
)
if STYLE_PATH.exists():
    ui.add_css(STYLE_PATH.read_text(encoding="utf-8"))

# Global state
messages = []


def refocus_input() -> None:
    """Return focus to the input in a NiceGUI-version-safe way."""
    try:
        input_field.run_method("focus")
    except Exception:
        # Fallback for environments where direct method dispatch differs.
        ui.run_javascript("document.querySelector('input')?.focus()")


def render_tool_payload(data: dict[str, Any]) -> None:
    """Render tool payload with expenses table and metrics."""
    expenses = data.get("expenses")

    if isinstance(expenses, list) and expenses:
        df = pd.DataFrame(expenses)
        desired = ["id", "expense_date", "category", "description", "amount", "created_at"]
        cols = [c for c in desired if c in df.columns]
        with ui.card().classes("tool-card"):
            ui.label("Expenses").classes("text-lg font-bold")
            rows = df[cols].to_dict("records")
            columns = [{"name": c, "label": c.replace("_", " ").title(), "field": c, "sortable": True} for c in cols]
            ui.table(rows=rows, columns=columns, row_key="id", pagination=10).props("flat bordered dense")

    if "total_amount" in data or "by_category" in data:
        expense_count = data.get("expense_count", data.get("count", 0))
        with ui.row().classes("w-full metric-row"):
            with ui.card().classes("metric-card col"):
                ui.metric("Total", f"${float(data.get('total_amount', 0)):.2f}")
            with ui.card().classes("metric-card col"):
                ui.metric("Count", str(expense_count))

        by_category = data.get("by_category", {})
        if isinstance(by_category, dict) and by_category:
            category_df = pd.DataFrame(
                [{"category": k, "total": v} for k, v in by_category.items()]
            )
            with ui.card().classes("tool-card"):
                ui.label("Breakdown by Category").classes("text-lg font-bold")
                category_rows = category_df.to_dict("records")
                category_columns = [
                    {"name": "category", "label": "Category", "field": "category", "sortable": True},
                    {"name": "total", "label": "Total", "field": "total", "sortable": True},
                ]
                ui.table(
                    rows=category_rows,
                    columns=category_columns,
                    row_key="category",
                    pagination=10,
                ).props("flat bordered dense")

    if not data:
        with ui.card().classes("tool-card"):
            ui.label("No structured data returned for this response.").classes("text-sm text-gray-500")


def extract_tool_data(tool_payload: Any) -> dict[str, Any]:
    """Normalize tool payloads from different MCP/client shapes."""
    if not isinstance(tool_payload, dict):
        return {}

    # Already in renderable shape.
    if any(key in tool_payload for key in ("expenses", "total_amount", "by_category", "expense_count")):
        return tool_payload

    data = tool_payload.get("data")
    if isinstance(data, dict):
        return data

    structured = tool_payload.get("structuredContent")
    if isinstance(structured, dict):
        if isinstance(structured.get("data"), dict):
            return structured["data"]
        return structured

    content = tool_payload.get("content")
    if isinstance(content, list):
        for item in content:
            if not isinstance(item, dict) or item.get("type") != "text":
                continue
            text = str(item.get("text", "")).strip()
            if not text:
                continue
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return extract_tool_data(parsed)

    return {}


async def send_message() -> None:
    """Handle sending messages to the chat API."""
    user_prompt = input_field.value.strip()
    if not user_prompt:
        return

    input_field.value = ""
    refocus_input()

    # Add user message to chat display
    with chat_display:
        with ui.chat_message(name="You", sent=True).classes("chat-bubble user-bubble"):
            ui.markdown(user_prompt)

    messages.append({"role": "user", "content": user_prompt})
    ui.run_javascript("requestAnimationFrame(() => window.scrollTo(0, document.body.scrollHeight));")

    # Build history for API request
    history_payload = [
        {"role": msg["role"], "content": msg["content"]}
        for msg in messages[:-1]
        if msg["role"] in {"user", "assistant"}
    ]

    # Show thinking indicator
    with chat_display:
        thinking_msg = ui.chat_message(name="Assistant").classes("chat-bubble assistant-bubble")
        with thinking_msg:
            with ui.row().classes("items-center gap-2"):
                ui.spinner(size="sm")
                ui.label("Working...").classes("text-sm text-gray-500")

    try:
        response = requests.post(
            f"{CLIENT_API_URL}/chat",
            json={"message": user_prompt, "history": history_payload},
            timeout=60,
        )
        response.raise_for_status()
        payload = response.json()
        answer = payload.get("answer", "No response")
        tool_payload = payload.get("tool_payload")

        messages.append(
            {
                "role": "assistant",
                "content": answer,
                "tool_payload": tool_payload,
            }
        )

        # Remove thinking message
        thinking_msg.delete()

        # Display assistant response and tool payload
        with chat_display:
            with ui.chat_message(name="Assistant").classes("chat-bubble assistant-bubble"):
                ui.markdown(answer)
                if tool_payload:
                    render_tool_payload(extract_tool_data(tool_payload))
        ui.run_javascript("requestAnimationFrame(() => window.scrollTo(0, document.body.scrollHeight));")

    except RequestsConnectionError:
        err = (
            f"Cannot reach API at {CLIENT_API_URL}. "
            "Start it with `python main.py` (recommended) or "
            "`python -m uvicorn client.api:app --host 127.0.0.1 --port 8000`."
        )
        thinking_msg.delete()
        with chat_display:
            with ui.chat_message(name="Assistant").classes("chat-bubble assistant-bubble"):
                ui.markdown(f"❌ Error: {err}").classes("error-text")
        messages.append({"role": "assistant", "content": err})
    except RequestException as exc:
        err = f"Request failed: {exc}"
        thinking_msg.delete()
        with chat_display:
            with ui.chat_message(name="Assistant").classes("chat-bubble assistant-bubble"):
                ui.markdown(f"❌ Error: {err}").classes("error-text")
        messages.append({"role": "assistant", "content": err})
    except Exception as exc:
        err = f"Request failed: {exc}"
        thinking_msg.delete()
        with chat_display:
            with ui.chat_message(name="Assistant").classes("chat-bubble assistant-bubble"):
                ui.markdown(f"❌ Error: {err}").classes("error-text")
        messages.append({"role": "assistant", "content": err})
    finally:
        refocus_input()


# UI Layout
with ui.column().classes("w-full app-shell"):
    # Header
    with ui.card().classes("w-full app-header"):
        with ui.row().classes("w-full items-center justify-between"):
            with ui.column().classes("gap-1"):
                ui.label("Expense Manager").classes("text-2xl app-title")
                ui.label("Track, query, and summarize expenses with MCP tools.").classes("app-subtitle")
            with ui.row().classes("items-center gap-2"):
                ui.label("MCP Powered").classes("status-chip")
                ui.label("FastAPI + NiceGUI").classes("status-chip")

    # Chat display area
    chat_display = ui.column().classes("w-full gap-2 chat-panel")
    chat_display.style("min-height: 56vh; max-height: 64vh; overflow-y: auto;")

    # Input area
    with ui.row().classes("w-full gap-2 items-center input-dock"):
        input_field = ui.input(
            placeholder="Ask to add, view, filter, delete, or summarize expenses..."
        ).classes("flex-1 chat-input").props("outlined")
        ui.button("Send", on_click=send_message).classes("send-btn").props("unelevated")

# Allow sending with Enter key
input_field.on("keydown.enter", send_message)

ui.run(title="Expense Manager Chat", port=8501)
