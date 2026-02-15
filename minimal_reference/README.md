# Minimal MCP Reference (With UI + LLM)

This is a clean reference layout you can copy into another project.

## Folder Structure

```text
minimal_reference/
├── __init__.py
├── README.md
├── requirements.txt
├── api/
│   ├── __init__.py
│   ├── app.py
│   └── schemas.py
├── client/
│   ├── __init__.py
│   └── mcp_client.py
├── server/
│   ├── __init__.py
│   └── mcp_server.py
└── ui/
    ├── __init__.py
    └── app.py
```

## What Each Part Does

- `server/mcp_server.py`: minimal FastMCP server with tools (`add`, `ping`)
- `client/mcp_client.py`: minimal MCP HTTP JSON-RPC client
- `api/app.py`: FastAPI API layer (`/health`, `/tool/ping`, `/tool/add`, `/chat`)
- `ui/app.py`: minimal NiceGUI chat UI hitting the API `/chat`

## Install

```bash
pip install -r minimal_reference/requirements.txt
```

## Run

### 1) Start MCP server

```bash
python -m minimal_reference.server.mcp_server
```

Runs on: `http://127.0.0.1:9001/mcp`

### 2) Start API

```bash
uvicorn minimal_reference.api.app:app --host 127.0.0.1 --port 9000 --reload
```

Runs on: `http://127.0.0.1:9000`

### 3) Start UI

```bash
python -m minimal_reference.ui.app
```

Runs on: `http://127.0.0.1:9002`

## LLM Setup (Optional)

Set env vars before starting API:

```bash
set GROQ_API_KEY=your_key_here
set GROQ_MODEL=llama-3.3-70b-versatile
```

If `GROQ_API_KEY` is not set, `/chat` returns a helpful message instead of failing.
