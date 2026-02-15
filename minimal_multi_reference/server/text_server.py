from __future__ import annotations

from fastmcp import FastMCP

mcp = FastMCP(name="text-server")


@mcp.tool(description="Convert text to uppercase.")
async def uppercase(text: str) -> dict[str, str]:
    return {"result": text.upper()}


@mcp.tool(description="Count words in text.")
async def word_count(text: str) -> dict[str, int]:
    count = len([w for w in text.strip().split() if w])
    return {"result": count}


def main() -> None:
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=9102,
        path="/mcp",
        json_response=True,
    )


if __name__ == "__main__":
    main()
