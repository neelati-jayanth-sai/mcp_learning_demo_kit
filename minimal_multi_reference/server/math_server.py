from __future__ import annotations

from fastmcp import FastMCP

mcp = FastMCP(name="math-server")


@mcp.tool(description="Add two numbers.")
async def add(a: float, b: float) -> dict[str, float]:
    return {"result": a + b}


@mcp.tool(description="Multiply two numbers.")
async def multiply(a: float, b: float) -> dict[str, float]:
    return {"result": a * b}


def main() -> None:
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=9101,
        path="/mcp",
        json_response=True,
    )


if __name__ == "__main__":
    main()
