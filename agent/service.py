from __future__ import annotations

import json
import logging
import os
from datetime import date
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq

from agent.guardrails import ensure_allowed_tool
from agent.tools import build_tools, parse_tool_output
from client.mcp_client import MCPHttpClient
from client.schemas import ChatMessage

load_dotenv()
_logger = logging.getLogger(__name__)


BASE_SYSTEM_PROMPT = """
You are an Expense Management assistant.
Rules:
1) You can only use the provided tools for expense operations.
2) Never fabricate IDs, totals, or rows.
3) For database operations, call tools instead of answering from memory.
4) Keep responses concise and confirm actions.
5) If a tool fails, explain the error plainly and ask for corrected input.
""".strip()


class ExpenseAgent:
    def __init__(
        self,
        groq_model: str,
        groq_api_key: str,
        mcp_endpoint: str,
    ) -> None:
        self.mcp_client = MCPHttpClient(endpoint=mcp_endpoint)
        self.tools = build_tools(self.mcp_client)
        self.tool_map = {tool.name: tool for tool in self.tools}

        llm = ChatGroq(
            model=groq_model,
            api_key=groq_api_key,
            temperature=0,
        )
        self.llm_with_tools = llm.bind_tools(self.tools)

    async def chat(self, message: str, history: list[ChatMessage]) -> dict[str, Any]:
        max_history_turns = int(os.getenv("AGENT_MAX_HISTORY_TURNS", "12"))
        max_iterations = int(os.getenv("AGENT_MAX_TOOL_ITERATIONS", "6"))
        effective_history = history[-max_history_turns:]
        system_prompt = (
            f"{BASE_SYSTEM_PROMPT}\n"
            f"Context date: {date.today().isoformat()}."
        )
        messages: list[Any] = [SystemMessage(content=system_prompt)]

        for turn in effective_history:
            if turn.role == "user":
                messages.append(HumanMessage(content=turn.content))
            else:
                messages.append(AIMessage(content=turn.content))

        messages.append(HumanMessage(content=message))

        latest_payload: dict[str, Any] | None = None
        seen_call_signatures: set[str] = set()
        tool_failure_count = 0

        for _ in range(max_iterations):
            ai_message = await self.llm_with_tools.ainvoke(messages)
            messages.append(ai_message)

            tool_calls = getattr(ai_message, "tool_calls", None) or []
            if not tool_calls:
                final_answer = ai_message.content
                if not isinstance(final_answer, str):
                    final_answer = str(final_answer)
                if not final_answer.strip():
                    final_answer = "I could not generate a final response. Please try rephrasing your request."
                return {
                    "answer": final_answer,
                    "tool_payload": latest_payload,
                }

            for call in tool_calls:
                tool_name = str(call.get("name", ""))
                tool_args = call.get("args", {}) or {}
                tool_call_id = call.get("id", "")
                call_signature = f"{tool_name}:{json.dumps(tool_args, sort_keys=True, default=str)}"

                try:
                    ensure_allowed_tool(tool_name)
                    if call_signature in seen_call_signatures:
                        raise RuntimeError(
                            f"Duplicate tool call detected for '{tool_name}'. "
                            "Try providing more specific input."
                        )
                    seen_call_signatures.add(call_signature)

                    tool = self.tool_map[tool_name]
                    raw_result = await tool.ainvoke(tool_args)
                    parsed = parse_tool_output(raw_result)
                    latest_payload = parsed
                    if not parsed.get("ok", True):
                        tool_failure_count += 1
                except Exception as exc:
                    _logger.exception("Tool execution failed for %s", tool_name)
                    tool_failure_count += 1
                    parsed = {
                        "ok": False,
                        "error": {
                            "code": "tool_execution_error",
                            "message": str(exc),
                        },
                    }
                    latest_payload = parsed

                messages.append(
                    ToolMessage(
                        content=json.dumps(parsed, ensure_ascii=True),
                        name=tool_name,
                        tool_call_id=tool_call_id,
                    )
                )

                if tool_failure_count >= 2:
                    return {
                        "answer": (
                            "I hit repeated tool failures while processing your request. "
                            "Please check date/amount/category inputs and try again."
                        ),
                        "tool_payload": latest_payload,
                    }

        return {
            "answer": (
                "I reached the tool-call iteration limit. Please refine the request "
                "with specific action, amount, category, and date."
            ),
            "tool_payload": latest_payload,
        }


def build_agent_from_env() -> ExpenseAgent:
    groq_api_key = os.getenv("GROQ_API_KEY", "")
    if not groq_api_key:
        raise RuntimeError("GROQ_API_KEY is missing")

    groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    mcp_endpoint = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8001/mcp")

    return ExpenseAgent(
        groq_model=groq_model,
        groq_api_key=groq_api_key,
        mcp_endpoint=mcp_endpoint,
    )
