from __future__ import annotations

from fastmcp import FastMCP

mcp = FastMCP(name="minimal-reference")


@mcp.tool(description="Add two numbers.")
async def add(a: float, b: float) -> dict[str, float]:
    return {"result": a + b}


@mcp.tool(description="Health check tool.")
async def ping() -> dict[str, str]:
    return {"status": "ok"}


def main() -> None:
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=9001,
        path="/mcp",
        json_response=True,
    )


if __name__ == "__main__":
    main()
