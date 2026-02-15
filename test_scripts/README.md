# Smoke Test Scripts

These scripts auto-start required services, run endpoint checks, and shut everything down.

## 1) Test single-reference setup

```bash
python test_scripts/test_minimal_reference.py
```

Checks:
- `minimal_reference` MCP server
- `minimal_reference` API
- `/health`, `/tool/ping`, `/tool/add`, `/chat`

## 2) Test multi-reference setup

```bash
python test_scripts/test_minimal_multi_reference.py
```

Checks:
- math MCP server
- text MCP server
- multi API
- `/health`, `/math/add`, `/math/multiply`, `/text/uppercase`, `/text/word-count`, `/combo`

## Notes

- Scripts require `uvicorn`, `httpx`, and respective reference dependencies installed.
- If ports are already in use, stop existing processes first.
