# Minimal Multi MCP Reference

Reference setup for:
- multiple MCP servers
- multiple MCP clients in one API

## Folder Structure

```text
minimal_multi_reference/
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
└── server/
    ├── __init__.py
    ├── math_server.py
    └── text_server.py
```

## Ports

- Math MCP server: `http://127.0.0.1:9101/mcp`
- Text MCP server: `http://127.0.0.1:9102/mcp`
- API: `http://127.0.0.1:9100`

## Install

```bash
pip install -r minimal_multi_reference/requirements.txt
```

## Run

### 1) Start math MCP server

```bash
python -m minimal_multi_reference.server.math_server
```

### 2) Start text MCP server

```bash
python -m minimal_multi_reference.server.text_server
```

### 3) Start API (uses two MCP clients)

```bash
uvicorn minimal_multi_reference.api.app:app --host 127.0.0.1 --port 9100 --reload
```

## API Endpoints

- `GET /health`
- `POST /math/add`
- `POST /math/multiply`
- `POST /text/uppercase`
- `POST /text/word-count`
- `POST /combo` (calls both MCP servers in one request)

### Example Requests

```bash
curl -X POST http://127.0.0.1:9100/math/add -H "content-type: application/json" -d "{\"a\": 2, \"b\": 3}"
```

```bash
curl -X POST http://127.0.0.1:9100/text/uppercase -H "content-type: application/json" -d "{\"text\": \"hello mcp\"}"
```

```bash
curl -X POST http://127.0.0.1:9100/combo -H "content-type: application/json" -d "{\"a\": 5, \"b\": 7, \"text\": \"multi server\"}"
```

## Optional Env Overrides

- `MATH_MCP_SERVER_URL`
- `TEXT_MCP_SERVER_URL`
