"""Reserve a worst-case cost before sending a request to a paid provider."""

import os
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

DEFAULT_CAP_USD = Decimal("20")
NANODOLLARS = 10**9


def _nanodollars(amount: Decimal) -> int:
    if not amount.is_finite() or amount < 0:
        raise ValueError("USD amounts must be finite and nonnegative")
    numerator, denominator = amount.as_integer_ratio()
    return (numerator * NANODOLLARS + denominator - 1) // denominator


class BudgetExceeded(RuntimeError):
    """A reservation would take the ledger over the configured cap."""


class BudgetLedger:
    """Account for concurrent calls with atomic SQLite reservations."""

    def __init__(self, path: Path, cap: Decimal | None = None):
        self.path = path
        cap = (
            cap
            if cap is not None
            else Decimal(os.getenv("HERCULEAN_LLM_CAP_USD", str(DEFAULT_CAP_USD)))
        )
        self.cap = int(cap * NANODOLLARS) if cap.is_finite() and cap >= 0 else -1
        if self.cap < 0:
            raise ValueError("Invalid budget cap")
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS calls (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    model TEXT NOT NULL,
                    amount INTEGER NOT NULL,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    settled INTEGER NOT NULL DEFAULT 0
                )
                """
            )

    def reserve(self, model: str, maximum_cost: Decimal) -> str:
        """Return a reservation ID or raise before any provider request is sent."""
        amount = _nanodollars(maximum_cost)
        reservation = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            (committed,) = db.execute("SELECT COALESCE(SUM(amount), 0) FROM calls").fetchone()
            if committed + amount > self.cap:
                raise BudgetExceeded("LLM budget exhausted")
            db.execute(
                "INSERT INTO calls(id, model, amount) VALUES (?, ?, ?)",
                (reservation, model, amount),
            )
        return reservation

    def settle(
        self, reservation: str, cost: Decimal, input_tokens: int, output_tokens: int
    ) -> None:
        """Record actual usage. Uncertain requests stay reserved at their maximum."""
        amount = _nanodollars(cost)
        if min(input_tokens, output_tokens) < 0:
            raise ValueError("Token counts must be nonnegative")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT amount, settled FROM calls WHERE id = ?", (reservation,)
            ).fetchone()
            if row is None or row[1]:
                raise ValueError("Unknown or already settled reservation")
            db.execute(
                """
                UPDATE calls SET amount = ?, input_tokens = ?, output_tokens = ?, settled = 1
                WHERE id = ?
                """,
                (amount, input_tokens, output_tokens, reservation),
            )
        if amount > row[0]:
            raise RuntimeError("Provider billed more than the reserved maximum")

    def committed_usd(self) -> Decimal:
        """Return settled spend plus outstanding worst-case reservations."""
        with closing(sqlite3.connect(self.path)) as db:
            (amount,) = db.execute("SELECT COALESCE(SUM(amount), 0) FROM calls").fetchone()
        return Decimal(amount) / NANODOLLARS
