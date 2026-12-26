import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

DB_PATH = Path(__file__).with_name("expenses.db")


def connect():
    return sqlite3.connect(DB_PATH)


def init_db():
    with closing(connect()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                type     TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                category TEXT NOT NULL,
                amount   REAL NOT NULL CHECK (amount > 0),
                note     TEXT DEFAULT '',
                date     TEXT NOT NULL
            )
        """)


def add_transaction(t_type, category, amount, note="", t_date=None):
    with closing(connect()) as conn, conn:
        conn.execute(
            "INSERT INTO transactions (type, category, amount, note, date) "
            "VALUES (?, ?, ?, ?, ?)",
            (t_type, category, amount, note, t_date or date.today().isoformat()),
        )


def get_summary():
    """Return (total_income, total_expense, balance)."""
    with closing(connect()) as conn:
        totals = dict(conn.execute(
            "SELECT type, SUM(amount) FROM transactions GROUP BY type"
        ).fetchall())
    income = totals.get("income", 0)
    expense = totals.get("expense", 0)
    return income, expense, income - expense



def get_transactions():
    with closing(connect()) as conn:
        return conn.execute(
            "SELECT id, date, type, category, amount, note "
            "FROM transactions ORDER BY date DESC, id DESC"
        ).fetchall()


def delete_transaction(t_id):
    with closing(connect()) as conn, conn:
        conn.execute("DELETE FROM transactions WHERE id = ?", (t_id,))