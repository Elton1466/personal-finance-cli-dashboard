"""Atomic JSON persistence repository (v2.1 schema, backward-compatible with v2.0)."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from personal_finance.exceptions import DataLoadError, DataSaveError, ValidationError
from personal_finance.models import Budget, Goal, Transaction

logger = logging.getLogger(__name__)

SCHEMA_VERSION = "2.1"


@dataclass
class LedgerSnapshot:
    """In-memory snapshot of persisted ledger entities."""

    transactions: list[Transaction] = field(default_factory=list)
    budgets: dict[str, Budget] = field(default_factory=dict)
    goals: dict[str, Goal] = field(default_factory=dict)


class JsonLedgerRepository:
    """Stores and loads financial ledger data safely using atomic JSON file writes."""

    def __init__(self, file_path: Path | str) -> None:
        self.file_path = Path(file_path)

    def load(self) -> LedgerSnapshot:
        """Load ledger data from JSON.

        Returns an empty snapshot only if the file does not exist.
        Raises ``DataLoadError`` if the file is unreadable, corrupted, or contains
        malformed records so existing data is never silently overwritten.
        """
        if not self.file_path.exists():
            logger.info("Ledger file %s does not exist; starting empty ledger.", self.file_path)
            return LedgerSnapshot()

        try:
            raw_text = self.file_path.read_text(encoding="utf-8")
            payload: Any = json.loads(raw_text)
        except (OSError, json.JSONDecodeError) as exc:
            raise DataLoadError(
                f"Failed to read or parse ledger JSON '{self.file_path}': {exc}"
            ) from exc

        if not isinstance(payload, dict):
            raise DataLoadError(
                f"Invalid ledger format in '{self.file_path}': root JSON value must be an object."
            )

        transactions: list[Transaction] = []
        budgets: dict[str, Budget] = {}
        goals: dict[str, Goal] = {}

        try:
            raw_transactions = payload.get("transactions", [])
            if not isinstance(raw_transactions, list):
                raise DataLoadError("Field 'transactions' must be a JSON array.")
            for idx, item in enumerate(raw_transactions):
                if not isinstance(item, dict):
                    raise DataLoadError(f"Transaction at index {idx} must be a JSON object.")
                transactions.append(Transaction.from_dict(item))

            raw_budgets = payload.get("budgets", [])
            if not isinstance(raw_budgets, list):
                raise DataLoadError("Field 'budgets' must be a JSON array.")
            for idx, item in enumerate(raw_budgets):
                if not isinstance(item, dict):
                    raise DataLoadError(f"Budget at index {idx} must be a JSON object.")
                budget = Budget.from_dict(item)
                budgets[budget.key] = budget

            raw_goals = payload.get("goals", [])
            if not isinstance(raw_goals, list):
                raise DataLoadError("Field 'goals' must be a JSON array.")
            for idx, item in enumerate(raw_goals):
                if not isinstance(item, dict):
                    raise DataLoadError(f"Goal at index {idx} must be a JSON object.")
                goal = Goal.from_dict(item)
                goals[goal.name] = goal
        except ValidationError as exc:
            raise DataLoadError(
                f"Corrupted record in ledger '{self.file_path}': {exc}"
            ) from exc

        transactions.sort(key=lambda t: (t.date, t.id))
        logger.info(
            "Loaded %d transactions, %d budgets, %d goals from %s.",
            len(transactions),
            len(budgets),
            len(goals),
            self.file_path,
        )
        return LedgerSnapshot(transactions=transactions, budgets=budgets, goals=goals)

    def save(self, snapshot: LedgerSnapshot) -> None:
        """Persist ledger snapshot atomically via temp file + ``os.replace``."""
        payload = {
            "version": SCHEMA_VERSION,
            "transactions": [t.to_dict() for t in snapshot.transactions],
            "budgets": [b.to_dict() for b in snapshot.budgets.values()],
            "goals": [g.to_dict() for g in snapshot.goals.values()],
        }

        parent_dir = self.file_path.parent
        tmp_path: str | None = None
        try:
            parent_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=parent_dir,
                prefix=f".{self.file_path.name}.",
                suffix=".tmp",
                delete=False,
            ) as tmp_file:
                tmp_path = tmp_file.name
                json.dump(payload, tmp_file, ensure_ascii=False, indent=2)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())

            os.replace(tmp_path, self.file_path)
            tmp_path = None
            logger.info("Atomically saved ledger to %s.", self.file_path)
        except OSError as exc:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
            raise DataSaveError(f"Failed to save ledger to '{self.file_path}': {exc}") from exc
