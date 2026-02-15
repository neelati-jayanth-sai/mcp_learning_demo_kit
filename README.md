# Expense Management Application with MCP

Production-style end-to-end Expense Management system using **Model Context Protocol (MCP)**, FastMCP server tools, LangChain + Groq agent, and a modern NiceGUI chat UI.

## 1) Architecture Overview

- **MCP Server (`/server`)**
  - Built with `FastMCP`.
  - Exposes tools:
    - `add_expense`
    - `view_expenses`
    - `delete_expense`
    - `summarize_expenses`
  - Uses async repository layer backed by SQLite.
  - Returns structured JSON envelopes (`ok`, `message`, `data` or `error`).

- **Database (`/database`)**
  - Async SQLite access with `aiosqlite`.
  - Schema initialization and repository methods.
  - Supports filters for `start_date`, `end_date`, `category`.

- **Agent (`/agent`)**
  - Uses `langchain-groq` for LLM.
  - Tool-calling loop with strict allowlist guardrails.
  - LLM cannot access DB directly; only MCP tools are callable.
  - Input normalization and validation before tool execution.

- **Client API (`/client`)**
  - FastAPI service exposing `/chat` endpoint.
  - Converts UI requests into agent requests.
  - Calls MCP server through a dedicated async JSON-RPC MCP client.

- **Frontend (`/ui`)**
  - Nicegui chat UI (modern web interface).
  - Clean and responsive design with cards and metrics.
  - Renders structured expense tables and summary metrics.

## 2) Folder Structure

```text
mcp_demo_project/
├── agent/
│   ├── __init__.py
│   ├── guardrails.py
│   ├── service.py
│   └── tools.py
├── client/
│   ├── __init__.py
│   ├── api.py
│   ├── mcp_client.py
│   └── schemas.py
├── database/
│   ├── __init__.py
│   ├── db.py
│   ├── models.py
│   └── repository.py
├── server/
│   ├── __init__.py
│   ├── mcp_server.py
│   └── schemas.py
├── ui/
│   ├── app.py
│   └── style.css
├── data/
├── .env.example
├── README.md
└── requirements.txt
```

## 3) Server Code (MCP Tools)

- File: `server/mcp_server.py`
- Uses FastMCP with async tool functions:
  - `add_expense(amount, category, expense_date, description="")`
  - `view_expenses(start_date=None, end_date=None, category=None, limit=100, offset=0)`
  - `delete_expense(expense_id)`
  - `summarize_expenses(start_date=None, end_date=None, category=None)`
- Tool inputs validated via `server/schemas.py`.
- Data access through `database/repository.py`.

## 4) Client Agent Code

- `client/mcp_client.py`: async MCP JSON-RPC caller for `tools/call`.
- `agent/guardrails.py`: allowlist and argument checks.
- `agent/tools.py`: LangChain tool wrappers mapped to MCP tools.
- `agent/service.py`: Groq-powered tool-calling loop.
- `client/api.py`: FastAPI `/chat` endpoint.

## 5) Frontend Code

- `ui/app.py`: NiceGUI chat app with async message handling.
- Built-in styling with NiceGUI components (cards, metrics, dataframes).
- Displays:
  - Chat responses
  - Expense table when tool returns rows
  - Summary metrics and category breakdown

## 6) Run Instructions

### Prerequisites

- Python 3.10+
- Groq API key

### Setup

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Set `GROQ_API_KEY` in `.env`.

### Start Everything (Single Command)

```bash
python main.py
```

This automatically starts:
- **MCP Server** (port 5555)
- **FastAPI Client** (port 8000)
- **NiceGUI UI** (port 8501 - opens in browser)

Press `Ctrl+C` to stop all services.

### Manual Setup (Optional - If Running Separately)

**Terminal 1 - MCP Server:**
```bash
python -m server.mcp_server
```

**Terminal 2 - Client API:**
```bash
uvicorn client.api:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 3 - UI:**
```bash
python -m ui.app
```

Open `http://localhost:8501`.

## Example Prompts (All Tools)

- **Add expense**
  - `Add an expense of 18.75 for food on 2026-02-14 with description lunch.`
- **View expenses**
  - `Show my last 20 expenses.`
- **Filter by date/category**
  - `List transport expenses from 2026-02-01 to 2026-02-15.`
- **Delete expense**
  - `Delete expense with id 3.`
- **Summarize totals**
  - `Summarize all expenses for 2026-02.`
  - `What is the total spend for food in January 2026?`

## Notes

- If your FastMCP deployment uses a non-`/mcp` path, update `MCP_SERVER_URL` in `.env`.
- SQLite database file is created automatically in `data/expenses.db`.
