from __future__ import annotations

import json
import uuid
from typing import Any

import httpx

class MCPClientError(RuntimeError):
    pass


class MCPHttpClient:
    """Minimal async JSON-RPC client for streamable HTTP MCP servers."""

    def __init__(self, endpoint: str, timeout: float = 30.0) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.timeout = timeout
        self._initialized = False
        self._session_id: str | None = None
        self._protocol_version: str = "2025-06-18"

    def _build_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "mcp-protocol-version": self._protocol_version,
        }
        if self._session_id:
            headers["mcp-session-id"] = self._session_id
        return headers

    async def _rpc(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": method,
            "params": params or {},
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(self.endpoint, json=payload, headers=self._build_headers())

        if response.status_code >= 400:
            raise MCPClientError(f"MCP HTTP {response.status_code}: {response.text}")

        session_id = response.headers.get("mcp-session-id")
        if session_id:
            self._session_id = session_id

        body = response.json()
        if "error" in body:
            raise MCPClientError(str(body["error"]))

        return body.get("result", {})

    async def _initialize(self) -> None:
        if self._initialized:
            return
        result = await self._rpc(
            method="initialize",
            params={
                "protocolVersion": self._protocol_version,
                "clientInfo": {"name": "expense-chat-client", "version": "1.0.0"},
                "capabilities": {},
            },
        )
        negotiated = result.get("protocolVersion")
        if isinstance(negotiated, str) and negotiated:
            self._protocol_version = negotiated
        self._initialized = True

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        await self._initialize()

        result = await self._rpc(
            method="tools/call",
            params={"name": tool_name, "arguments": arguments},
        )
        return self._parse_tool_result(result)

    @staticmethod
    def _parse_tool_result(result: dict[str, Any]) -> dict[str, Any]:
        if "structuredContent" in result and isinstance(result["structuredContent"], dict):
            return result["structuredContent"]

        content = result.get("content", [])
        if isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text":
                    text = str(item.get("text", "")).strip()
                    if not text:
                        continue
                    try:
                        parsed = json.loads(text)
                        if isinstance(parsed, dict):
                            return parsed
                    except json.JSONDecodeError:
                        return {"ok": True, "message": text, "data": {}}

        if isinstance(result, dict):
            return result

        return {"ok": False, "error": {"code": "parse_error", "message": "Unexpected MCP response"}}
