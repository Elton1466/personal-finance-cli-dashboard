"""Core financial domain models using exact Decimal arithmetic."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import uuid4

from personal_finance.exceptions import ValidationError
from personal_finance.validators import quantize_money


class TransactionType(str, Enum):
    """Canonical transaction direction."""

    INCOME = "income"
    EXPENSE = "expense"

    @classmethod
    def parse(cls, raw: str | TransactionType) -> TransactionType:
        """Parse English or legacy Portuguese transaction type labels."""
        if isinstance(raw, cls):
            return raw
        normalized = str(raw).strip().lower()
        if normalized in {"income", "credit", "receita", "crédito", "credito", "+"}:
            return cls.INCOME
        if normalized in {"expense", "debit", "despesa", "débito", "debito", "-"}:
            return cls.EXPENSE
        raise ValidationError(
            f"Invalid transaction type '{raw}'. Expected 'income' or 'expense'."
        )


class HealthStatus(str, Enum):
    """Financial health classification tiers."""

    NO_DATA = "no_data"
    EXCELLENT = "excellent"
    GOOD = "good"
    WARNING = "warning"
    CRITICAL = "critical"


def normalize_category_key(category: str) -> str:
    """Return case-insensitive canonical key for category matching."""
    return category.strip().casefold()


def _parse_date_field(value: date | datetime | str, field_name: str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
    raise ValidationError(f"Invalid date for '{field_name}': {value!r}")


def _to_positive_decimal(value: Decimal | int | float | str, field_name: str) -> Decimal:
    try:
        dec = value if isinstance(value, Decimal) else Decimal(str(value))
    except Exception as exc:
        raise ValidationError(f"Invalid numeric value for '{field_name}': {value!r}") from exc

    if not dec.is_finite() or dec <= Decimal("0"):
        raise ValidationError(f"'{field_name}' must be a finite value greater than zero.")
    return quantize_money(dec)


def _to_non_negative_decimal(value: Decimal | int | float | str, field_name: str) -> Decimal:
    try:
        dec = value if isinstance(value, Decimal) else Decimal(str(value))
    except Exception as exc:
        raise ValidationError(f"Invalid numeric value for '{field_name}': {value!r}") from exc

    if not dec.is_finite() or dec < Decimal("0"):
        raise ValidationError(f"'{field_name}' must be a finite value greater than or equal to zero.")
    return quantize_money(dec)


@dataclass
class Transaction:
    """Represents a single credit (income) or debit (expense) ledger entry."""

    description: str
    amount: Decimal
    transaction_type: TransactionType
    category: str
    date: date
    id: str = field(default_factory=lambda: uuid4().hex[:8])

    def __post_init__(self) -> None:
        self.id = str(self.id).strip() or uuid4().hex[:8]
        self.description = str(self.description).strip()
        self.category = str(self.category).strip()
        if not self.description:
            raise ValidationError("Transaction description cannot be empty.")
        if not self.category:
            raise ValidationError("Transaction category cannot be empty.")

        self.transaction_type = TransactionType.parse(self.transaction_type)
        self.amount = _to_positive_decimal(self.amount, "amount")
        self.date = _parse_date_field(self.date, "date")

    @property
    def signed_amount(self) -> Decimal:
        """Return positive Decimal for income and negative Decimal for expense."""
        return self.amount if self.transaction_type is TransactionType.INCOME else -self.amount

    def to_dict(self) -> dict[str, str]:
        """Serialize transaction to JSON-safe dictionary with exact string decimals."""
        return {
            "id": self.id,
            "description": self.description,
            "amount": f"{self.amount:.2f}",
            "type": self.transaction_type.value,
            "category": self.category,
            "date": self.date.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Transaction:
        """Deserialize transaction from JSON v2.1 or legacy v2.0 schema."""
        required = ("description", "amount", "type", "category", "date")
        for key in required:
            if key not in data:
                raise ValidationError(f"Missing required transaction field: '{key}'.")

        return cls(
            id=str(data.get("id") or uuid4().hex[:8]),
            description=str(data["description"]),
            amount=data["amount"],
            transaction_type=data["type"],
            category=str(data["category"]),
            date=data["date"],
        )


@dataclass
class Budget:
    """Represents a monthly spending limit for a category."""

    category: str
    limit: Decimal

    def __post_init__(self) -> None:
        self.category = str(self.category).strip()
        if not self.category:
            raise ValidationError("Budget category cannot be empty.")
        self.limit = _to_positive_decimal(self.limit, "limit")

    @property
    def key(self) -> str:
        """Case-insensitive canonical lookup key."""
        return normalize_category_key(self.category)

    def to_dict(self) -> dict[str, str]:
        """Serialize budget to JSON-safe dictionary."""
        return {
            "category": self.category,
            "limit": f"{self.limit:.2f}",
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Budget:
        """Deserialize budget from JSON v2.1 ('limit') or legacy v2.0 ('amount')."""
        if "category" not in data:
            raise ValidationError("Missing required budget field: 'category'.")
        raw_limit = data.get("limit", data.get("amount"))
        if raw_limit is None:
            raise ValidationError("Missing required budget field: 'limit'.")
        return cls(category=str(data["category"]), limit=raw_limit)


@dataclass
class Goal:
    """Represents a savings goal with target amount, saved progress, and deadline."""

    name: str
    target_amount: Decimal
    target_date: date
    saved_amount: Decimal = Decimal("0.00")
    created_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        self.name = str(self.name).strip()
        if not self.name:
            raise ValidationError("Goal name cannot be empty.")
        self.target_amount = _to_positive_decimal(self.target_amount, "target_amount")
        self.saved_amount = _to_non_negative_decimal(self.saved_amount, "saved_amount")
        self.target_date = _parse_date_field(self.target_date, "target_date")
        if not isinstance(self.created_at, datetime):
            self.created_at = datetime.now()

    @property
    def progress_percent(self) -> Decimal:
        """Return completion percentage (may exceed 100% if overfunded)."""
        return quantize_money((self.saved_amount / self.target_amount) * Decimal("100"))

    @property
    def remaining_amount(self) -> Decimal:
        """Return remaining amount needed (clamped at 0.00 when achieved)."""
        diff = self.target_amount - self.saved_amount
        return diff if diff > Decimal("0.00") else Decimal("0.00")

    def to_dict(self) -> dict[str, str]:
        """Serialize goal to JSON-safe dictionary."""
        return {
            "name": self.name,
            "target_amount": f"{self.target_amount:.2f}",
            "target_date": self.target_date.isoformat(),
            "saved_amount": f"{self.saved_amount:.2f}",
            "created_at": self.created_at.isoformat(timespec="seconds"),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Goal:
        """Deserialize goal from JSON v2.1 or legacy v2.0 schema."""
        for key in ("name", "target_amount", "target_date"):
            if key not in data:
                raise ValidationError(f"Missing required goal field: '{key}'.")

        raw_created = data.get("created_at")
        created_at = datetime.now()
        if isinstance(raw_created, datetime):
            created_at = raw_created
        elif isinstance(raw_created, str):
            for parser in (
                lambda s: datetime.fromisoformat(s),
                lambda s: datetime.strptime(s, "%d-%m-%Y %H:%M:%S"),
            ):
                try:
                    created_at = parser(raw_created.strip())
                    break
                except ValueError:
                    continue

        return cls(
            name=str(data["name"]),
            target_amount=data["target_amount"],
            target_date=data["target_date"],
            saved_amount=data.get("saved_amount", Decimal("0.00")),
            created_at=created_at,
        )


@dataclass(frozen=True)
class BudgetStatus:
    """Evaluated spending status against a monthly category budget."""

    category: str
    limit: Decimal
    spent: Decimal
    remaining: Decimal
    exceeded_by: Decimal
    consumption_percent: Decimal

    @property
    def is_exceeded(self) -> bool:
        return self.spent > self.limit


@dataclass(frozen=True)
class FinancialKPIs:
    """Aggregated financial KPIs computed over a transaction set."""

    transaction_count: int
    total_income: Decimal
    total_expenses: Decimal
    net_balance: Decimal
    savings_rate: Decimal
    income_commitment: Decimal
    health_status: HealthStatus


@dataclass(frozen=True)
class CategoryBreakdown:
    """Income, expense, and net totals for a single category."""

    category: str
    income: Decimal
    expenses: Decimal
    net: Decimal
    budget_status: BudgetStatus | None = None


@dataclass(frozen=True)
class MonthlyReport:
    """Structured monthly financial summary."""

    year: int
    month: int
    kpis: FinancialKPIs
    categories: list[CategoryBreakdown]
    transactions: list[Transaction]


@dataclass(frozen=True)
class CsvRowError:
    """Captures a rejected row during CSV import without corrupting valid rows."""

    line_number: int
    reason: str
    raw_row: list[str]


@dataclass(frozen=True)
class CsvImportResult:
    """Summary returned by CSV import operations."""

    imported_count: int
    rejected_rows: list[CsvRowError]
    transactions: list[Transaction]
