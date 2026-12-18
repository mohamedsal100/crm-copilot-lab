"""Read-only access to the CRM database.

All SQL lives here. Tools call these functions; the LLM never writes SQL.
"""
import sqlite3
from contextlib import closing
from datetime import date

from app.config import DB_PATH


def _query(sql: str, params: tuple = ()) -> list[dict]:
    if not DB_PATH.exists():
        raise FileNotFoundError("crm.db not found. Run: python data/seed_db.py")
    with closing(sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params).fetchall()]


def find_customers(name: str) -> list[dict]:
    """Case-insensitive partial match on company or contact name."""
    like = f"%{name.strip()}%"
    return _query(
        "SELECT * FROM customers WHERE company LIKE ? OR contact_name LIKE ? ORDER BY company",
        (like, like),
    )


def deals_for_customer(customer_id: int) -> list[dict]:
    return _query("SELECT title, value_egp, stage, expected_close FROM deals WHERE customer_id = ?", (customer_id,))


def interactions_for_customer(customer_id: int, limit: int = 5) -> list[dict]:
    return _query(
        "SELECT date, channel, summary FROM interactions WHERE customer_id = ? ORDER BY date DESC LIMIT ?",
        (customer_id, limit),
    )


def followups_due(on: date, owner: str | None = None) -> list[dict]:
    """Customers whose next_followup is on or before the given date (overdue included)."""
    sql = (
        "SELECT company, contact_name, phone, stage, owner, next_followup, notes FROM customers "
        "WHERE next_followup IS NOT NULL AND next_followup <= ?"
    )
    params: list = [on.isoformat()]
    if owner:
        sql += " AND owner LIKE ?"
        params.append(f"%{owner}%")
    return _query(sql + " ORDER BY next_followup", tuple(params))


def deals_by_stage(stage: str | None = None) -> list[dict]:
    sql = (
        "SELECT c.company, d.title, d.value_egp, d.stage, d.expected_close, c.owner "
        "FROM deals d JOIN customers c ON c.id = d.customer_id"
    )
    if stage:
        return _query(sql + " WHERE d.stage = ? ORDER BY d.value_egp DESC", (stage.lower(),))
    return _query(sql + " ORDER BY d.stage, d.value_egp DESC")
