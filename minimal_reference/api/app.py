from __future__ import annotations

import os
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException

from minimal_reference.api.schemas import AddRequest, ChatRequest, ChatResponse, ToolResponse
from minimal_reference.client.mcp_client import MCPClientError, MCPHttpClient

app = FastAPI(title="Minimal MCP + LLM API", version="1.0.0")

_mcp_client = MCPHttpClient(
    endpoint=os.getenv("MCP_SERVER_URL", "http://127.0.0.1:9001/mcp"),
)


async def _call_groq_chat(message: str, history: list[dict[str, str]]) -> str:
    api_key = os.getenv("GROQ_API_KEY", "")
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    if not api_key:
        return "Set GROQ_API_KEY to enable LLM chat."

    messages: list[dict[str, str]] = [
        {"role": "system", "content": "You are a concise assistant."},
        *history[-10:],
        {"role": "user", "content": message},
    ]
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=40) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            json=payload,
            headers=headers,
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"LLM error: {response.text}")

    data = response.json()
    try:
        return str(data["choices"][0]["message"]["content"]).strip()
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=502, detail=f"Invalid LLM response: {exc}") from exc


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/tool/ping", response_model=ToolResponse)
async def ping() -> ToolResponse:
    try:
        data = await _mcp_client.call_tool("ping")
        return ToolResponse(ok=True, data=data)
    except MCPClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/tool/add", response_model=ToolResponse)
async def add(request: AddRequest) -> ToolResponse:
    try:
        data = await _mcp_client.call_tool("add", {"a": request.a, "b": request.b})
        return ToolResponse(ok=True, data=data)
    except MCPClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    history = [{"role": msg.role, "content": msg.content} for msg in request.history]
    answer = await _call_groq_chat(request.message, history)
    return ChatResponse(answer=answer)
