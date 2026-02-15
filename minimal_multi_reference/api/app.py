from __future__ import annotations

import asyncio
import os

from fastapi import FastAPI, HTTPException

from minimal_multi_reference.api.schemas import ComboRequest, MathRequest, TextRequest, ToolResponse
from minimal_multi_reference.client.mcp_client import MCPClientError, MCPHttpClient

app = FastAPI(title="Multi MCP Reference API", version="1.0.0")

math_client = MCPHttpClient(
    endpoint=os.getenv("MATH_MCP_SERVER_URL", "http://127.0.0.1:9101/mcp"),
)
text_client = MCPHttpClient(
    endpoint=os.getenv("TEXT_MCP_SERVER_URL", "http://127.0.0.1:9102/mcp"),
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/math/add", response_model=ToolResponse)
async def add(request: MathRequest) -> ToolResponse:
    try:
        data = await math_client.call_tool("add", {"a": request.a, "b": request.b})
        return ToolResponse(ok=True, data=data)
    except MCPClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/math/multiply", response_model=ToolResponse)
async def multiply(request: MathRequest) -> ToolResponse:
    try:
        data = await math_client.call_tool("multiply", {"a": request.a, "b": request.b})
        return ToolResponse(ok=True, data=data)
    except MCPClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/text/uppercase", response_model=ToolResponse)
async def uppercase(request: TextRequest) -> ToolResponse:
    try:
        data = await text_client.call_tool("uppercase", {"text": request.text})
        return ToolResponse(ok=True, data=data)
    except MCPClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/text/word-count", response_model=ToolResponse)
async def word_count(request: TextRequest) -> ToolResponse:
    try:
        data = await text_client.call_tool("word_count", {"text": request.text})
        return ToolResponse(ok=True, data=data)
    except MCPClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/combo", response_model=ToolResponse)
async def combo(request: ComboRequest) -> ToolResponse:
    try:
        add_result, upper_result = await asyncio.gather(
            math_client.call_tool("add", {"a": request.a, "b": request.b}),
            text_client.call_tool("uppercase", {"text": request.text}),
        )
        return ToolResponse(
            ok=True,
            data={
                "math_add": add_result,
                "text_uppercase": upper_result,
            },
        )
    except MCPClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
