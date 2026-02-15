from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any, Optional

import aiosqlite

from database.db import init_db
from database.models import Expense, ExpenseFilter, ExpenseSummary

_logger = logging.getLogger(__name__)


class ExpenseRepository:
    """Async SQLite data access layer for expenses."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def add_expense(
        self,
        amount: float,
        category: str,
        expense_date: date,
        description: str = "",
    ) -> Expense:
        await init_db(self.db_path)
        query = """
            INSERT INTO expenses (amount, category, description, expense_date)
            VALUES (?, ?, ?, ?)
        """
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                query,
                (amount, category.strip(), description.strip(), expense_date.isoformat()),
            )
            await conn.commit()
            expense_id = cursor.lastrowid

        created = await self.get_by_id(expense_id)
        if created is None:
            raise RuntimeError("Expense insert failed")
        return created

    async def get_by_id(self, expense_id: int) -> Optional[Expense]:
        await init_db(self.db_path)
        query = """
            SELECT id, amount, category, description, expense_date, created_at
            FROM expenses
            WHERE id = ?
        """
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(query, (expense_id,))
            row = await cursor.fetchone()
        return self._row_to_expense(row) if row else None

    async def list_expenses(
        self,
        filters: ExpenseFilter,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Expense]:
        await init_db(self.db_path)
        where_clauses: list[str] = []
        params: list[Any] = []

        if filters.start_date:
            where_clauses.append("expense_date >= ?")
            params.append(filters.start_date.isoformat())
        if filters.end_date:
            where_clauses.append("expense_date <= ?")
            params.append(filters.end_date.isoformat())
        if filters.category:
            where_clauses.append("LOWER(category) = LOWER(?)")
            params.append(filters.category.strip())

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        query = f"""
            SELECT id, amount, category, description, expense_date, created_at
            FROM expenses
            {where_sql}
            ORDER BY expense_date DESC, id DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])

        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(query, tuple(params))
            rows = await cursor.fetchall()

        return [self._row_to_expense(row) for row in rows]

    async def delete_expense(self, expense_id: int) -> bool:
        await init_db(self.db_path)
        query = "DELETE FROM expenses WHERE id = ?"
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(query, (expense_id,))
            await conn.commit()
            deleted = cursor.rowcount > 0

        _logger.info("Delete expense id=%s success=%s", expense_id, deleted)
        return deleted

    async def summarize(self, filters: ExpenseFilter) -> ExpenseSummary:
        await init_db(self.db_path)
        where_clauses: list[str] = []
        params: list[Any] = []

        if filters.start_date:
            where_clauses.append("expense_date >= ?")
            params.append(filters.start_date.isoformat())
        if filters.end_date:
            where_clauses.append("expense_date <= ?")
            params.append(filters.end_date.isoformat())
        if filters.category:
            where_clauses.append("LOWER(category) = LOWER(?)")
            params.append(filters.category.strip())

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        totals_query = f"""
            SELECT COALESCE(SUM(amount), 0), COUNT(*)
            FROM expenses
            {where_sql}
        """
        category_query = f"""
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            {where_sql}
            GROUP BY category
            ORDER BY total DESC
        """

        async with aiosqlite.connect(self.db_path) as conn:
            totals_cursor = await conn.execute(totals_query, tuple(params))
            total_row = await totals_cursor.fetchone()

            category_cursor = await conn.execute(category_query, tuple(params))
            category_rows = await category_cursor.fetchall()

        by_category = {row[0]: float(row[1]) for row in category_rows}
        total_amount = float(total_row[0]) if total_row else 0.0
        expense_count = int(total_row[1]) if total_row else 0

        return ExpenseSummary(
            total_amount=round(total_amount, 2),
            expense_count=expense_count,
            by_category=by_category,
        )

    @staticmethod
    def _row_to_expense(row: aiosqlite.Row) -> Expense:
        created_at = row[5]
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))

        return Expense(
            id=int(row[0]),
            amount=float(row[1]),
            category=str(row[2]),
            description=str(row[3] or ""),
            expense_date=date.fromisoformat(str(row[4])),
            created_at=created_at,
        )
