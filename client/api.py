from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from agent.service import ExpenseAgent, build_agent_from_env
from client.schemas import ChatRequest, ChatResponse

load_dotenv()
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
_logger = logging.getLogger("expense_client_api")

app = FastAPI(title="Expense MCP Client API", version="1.0.0")
_agent: ExpenseAgent | None = None


@app.on_event("startup")
async def startup() -> None:
    global _agent
    _agent = build_agent_from_env()
    _logger.info("Expense client API started")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    if _agent is None:
        raise HTTPException(status_code=503, detail="Agent is not initialized")

    try:
        result = await _agent.chat(request.message, request.history)
        return ChatResponse(**result)
    except Exception as exc:
        _logger.exception("chat endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
