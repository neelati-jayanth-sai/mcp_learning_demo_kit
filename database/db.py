from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import aiosqlite

_logger = logging.getLogger(__name__)
_init_lock = asyncio.Lock()
_initialized_paths: set[str] = set()


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount REAL NOT NULL CHECK(amount > 0),
    category TEXT NOT NULL,
    description TEXT,
    expense_date TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


async def init_db(db_path: str) -> None:
    """Initialize SQLite schema exactly once per path."""
    resolved = str(Path(db_path).resolve())
    if resolved in _initialized_paths:
        return

    async with _init_lock:
        if resolved in _initialized_paths:
            return

        Path(resolved).parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(resolved) as conn:
            await conn.execute(CREATE_TABLE_SQL)
            await conn.commit()

        _initialized_paths.add(resolved)
        _logger.info("Database initialized at %s", resolved)
