"""Pure financial domain service decoupled from terminal UI and presentation."""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from pathlib import Path

from personal_finance.exceptions import NotFoundError, ValidationError
from personal_finance.models import (
    Budget,
    BudgetStatus,
    CategoryBreakdown,
    CsvImportResult,
    FinancialKPIs,
    Goal,
    HealthStatus,
    MonthlyReport,
    Transaction,
    TransactionType,
    normalize_category_key,
)
from personal_finance.storage.csv_io import export_transactions_csv, import_transactions_csv
from personal_finance.storage.json_repository import JsonLedgerRepository, LedgerSnapshot
from personal_finance.validators import parse_decimal_amount, quantize_money, validate_date_range

logger = logging.getLogger(__name__)

ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")


class FinanceService:
    """Orchestrates ledger mutations, queries, budgets, goals, KPIs, and persistence.

    This service contains zero ``print()`` calls or terminal formatting dependencies,
    making all business logic directly testable and reusable across CLI, headless,
    or future API frontends.
    """

    def __init__(self, repository: JsonLedgerRepository | None = None) -> None:
        self._repository = repository
        self.transactions: list[Transaction] = []
        self.budgets: dict[str, Budget] = {}
        self.goals: dict[str, Goal] = {}

    @classmethod
    def from_repository(cls, repository: JsonLedgerRepository) -> FinanceService:
        """Instantiate service and load existing ledger snapshot from repository."""
        service = cls(repository=repository)
        snapshot = repository.load()
        service.transactions = snapshot.transactions
        service.budgets = snapshot.budgets
        service.goals = snapshot.goals
        return service

    def save(self) -> None:
        """Persist current state using the configured repository."""
        if self._repository is None:
            return
        self._repository.save(
            LedgerSnapshot(
                transactions=self.transactions,
                budgets=self.budgets,
                goals=self.goals,
            )
        )

    # ------------------------------------------------------------------
    # Transactions CRUD & Querying
    # ------------------------------------------------------------------

    def add_transaction(
        self,
        *,
        description: str,
        amount: Decimal | int | float | str,
        transaction_type: TransactionType | str,
        category: str,
        tx_date: date | str,
    ) -> Transaction:
        """Validate, add, and chronologically sort a new transaction."""
        parsed_amount = (
            amount
            if isinstance(amount, Decimal)
            else parse_decimal_amount(amount, allow_negative=False, allow_zero=False)
        )
        tx = Transaction(
            description=description,
            amount=parsed_amount,
            transaction_type=TransactionType.parse(transaction_type),
            category=category,
            date=tx_date,  # type: ignore[arg-type]
        )
        self.transactions.append(tx)
        self._sort_transactions()
        logger.debug("Added transaction %s (%s %s).", tx.id, tx.transaction_type.value, tx.amount)
        return tx

    def get_transaction(self, transaction_id: str) -> Transaction:
        """Retrieve a transaction by exact ID or unique prefix match."""
        needle = transaction_id.strip()
        if not needle:
            raise NotFoundError("Transaction ID cannot be empty.")

        exact = [t for t in self.transactions if t.id == needle]
        if exact:
            return exact[0]

        prefix_matches = [t for t in self.transactions if t.id.startswith(needle)]
        if len(prefix_matches) == 1:
            return prefix_matches[0]
        if len(prefix_matches) > 1:
            raise ValidationError(
                f"Ambiguous transaction ID prefix '{needle}'. Provide more characters."
            )
        raise NotFoundError(f"Transaction '{needle}' not found.")

    def edit_transaction(
        self,
        transaction_id: str,
        *,
        description: str | None = None,
        amount: Decimal | int | float | str | None = None,
        transaction_type: TransactionType | str | None = None,
        category: str | None = None,
        tx_date: date | str | None = None,
    ) -> Transaction:
        """Update selected fields on an existing transaction identified by ID."""
        existing = self.get_transaction(transaction_id)
        idx = self.transactions.index(existing)

        new_amount: Decimal = (
            existing.amount
            if amount is None
            else (
                amount
                if isinstance(amount, Decimal)
                else parse_decimal_amount(amount, allow_negative=False, allow_zero=False)
            )
        )

        updated = Transaction(
            id=existing.id,
            description=existing.description if description is None else description,
            amount=new_amount,
            transaction_type=(
                existing.transaction_type
                if transaction_type is None
                else TransactionType.parse(transaction_type)
            ),
            category=existing.category if category is None else category,
            date=existing.date if tx_date is None else tx_date,  # type: ignore[arg-type]
        )
        self.transactions[idx] = updated
        self._sort_transactions()
        return updated

    def remove_transaction(self, transaction_id: str) -> Transaction:
        """Remove and return a transaction by ID."""
        existing = self.get_transaction(transaction_id)
        self.transactions.remove(existing)
        return existing

    def filter_transactions(
        self,
        *,
        category: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        transaction_type: TransactionType | str | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> list[Transaction]:
        """Filter transactions with independent or combined bounds."""
        validate_date_range(start_date, end_date)
        results = list(self.transactions)

        if category is not None and category.strip():
            target_cat = normalize_category_key(category)
            results = [t for t in results if normalize_category_key(t.category) == target_cat]

        if start_date is not None:
            results = [t for t in results if t.date >= start_date]

        if end_date is not None:
            results = [t for t in results if t.date <= end_date]

        if year is not None:
            results = [t for t in results if t.date.year == year]

        if month is not None:
            results = [t for t in results if t.date.month == month]

        if transaction_type is not None:
            parsed_type = TransactionType.parse(transaction_type)
            results = [t for t in results if t.transaction_type is parsed_type]

        return results

    def list_categories(self) -> list[str]:
        """Return sorted unique category display names across all transactions."""
        seen: dict[str, str] = {}
        for tx in self.transactions:
            key = normalize_category_key(tx.category)
            if key not in seen:
                seen[key] = tx.category
        return sorted(seen.values(), key=str.casefold)

    # ------------------------------------------------------------------
    # Budgets (Monthly-Scoped & Case-Insensitive)
    # ------------------------------------------------------------------

    def set_budget(self, category: str, limit: Decimal | int | float | str) -> Budget:
        """Create or update a monthly spending limit for a category (case-insensitive)."""
        parsed_limit = (
            limit
            if isinstance(limit, Decimal)
            else parse_decimal_amount(limit, allow_negative=False, allow_zero=False)
        )
        budget = Budget(category=category, limit=parsed_limit)
        self.budgets[budget.key] = budget
        return budget

    def evaluate_budgets(
        self,
        *,
        year: int | None = None,
        month: int | None = None,
        transactions: list[Transaction] | None = None,
    ) -> list[BudgetStatus]:
        """Evaluate budget consumption for a specific month or provided transaction subset.

        If ``transactions`` is not supplied and neither ``year`` nor ``month`` is passed,
        evaluates against the reference month of the latest recorded transaction (or
        current month if the ledger is empty) so monthly limits are not skewed by
        multi-month cumulative totals.
        """
        if transactions is not None:
            scoped = transactions
        else:
            ref_year, ref_month = self._resolve_budget_period(year, month)
            scoped = self.filter_transactions(year=ref_year, month=ref_month)

        statuses: list[BudgetStatus] = []
        for budget in sorted(self.budgets.values(), key=lambda b: b.category.casefold()):
            spent = sum(
                (
                    t.amount
                    for t in scoped
                    if t.transaction_type is TransactionType.EXPENSE
                    and normalize_category_key(t.category) == budget.key
                ),
                ZERO,
            )
            spent = quantize_money(spent)
            remaining = quantize_money(budget.limit - spent)
            exceeded_by = quantize_money(spent - budget.limit) if spent > budget.limit else ZERO
            consumption = quantize_money((spent / budget.limit) * HUNDRED)
            statuses.append(
                BudgetStatus(
                    category=budget.category,
                    limit=budget.limit,
                    spent=spent,
                    remaining=remaining,
                    exceeded_by=exceeded_by,
                    consumption_percent=consumption,
                )
            )
        return statuses

    def get_exceeded_budgets(
        self,
        *,
        year: int | None = None,
        month: int | None = None,
    ) -> list[BudgetStatus]:
        """Return only budgets exceeded for the resolved monthly period."""
        return [s for s in self.evaluate_budgets(year=year, month=month) if s.is_exceeded]

    # ------------------------------------------------------------------
    # Savings Goals
    # ------------------------------------------------------------------

    def set_goal(
        self,
        *,
        name: str,
        target_amount: Decimal | int | float | str,
        target_date: date | str,
    ) -> Goal:
        """Create or replace a savings goal."""
        parsed_target = (
            target_amount
            if isinstance(target_amount, Decimal)
            else parse_decimal_amount(target_amount, allow_negative=False, allow_zero=False)
        )
        goal = Goal(
            name=name,
            target_amount=parsed_target,
            target_date=target_date,  # type: ignore[arg-type]
        )
        self.goals[goal.name] = goal
        return goal

    def add_goal_contribution(
        self,
        goal_name: str,
        amount: Decimal | int | float | str,
    ) -> Goal:
        """Add a positive savings contribution to an existing goal."""
        matched_key = self._find_goal_key(goal_name)
        if matched_key is None:
            raise NotFoundError(f"Goal '{goal_name}' not found.")

        contribution = (
            amount
            if isinstance(amount, Decimal)
            else parse_decimal_amount(amount, allow_negative=False, allow_zero=False)
        )
        goal = self.goals[matched_key]
        goal.saved_amount = quantize_money(goal.saved_amount + contribution)
        return goal

    # ------------------------------------------------------------------
    # KPIs, Health Status & Reports
    # ------------------------------------------------------------------

    def calculate_kpis(
        self, transactions: list[Transaction] | None = None
    ) -> FinancialKPIs:
        """Calculate exact Decimal KPIs and health classification."""
        scoped = self.transactions if transactions is None else transactions
        total_income = quantize_money(
            sum(
                (t.amount for t in scoped if t.transaction_type is TransactionType.INCOME),
                ZERO,
            )
        )
        total_expenses = quantize_money(
            sum(
                (t.amount for t in scoped if t.transaction_type is TransactionType.EXPENSE),
                ZERO,
            )
        )
        net_balance = quantize_money(total_income - total_expenses)

        if not scoped:
            return FinancialKPIs(
                transaction_count=0,
                total_income=ZERO,
                total_expenses=ZERO,
                net_balance=ZERO,
                savings_rate=ZERO,
                income_commitment=ZERO,
                health_status=HealthStatus.NO_DATA,
            )

        if total_income > ZERO:
            savings_rate = quantize_money(((total_income - total_expenses) / total_income) * HUNDRED)
            income_commitment = quantize_money((total_expenses / total_income) * HUNDRED)
        else:
            savings_rate = Decimal("-100.00") if total_expenses > ZERO else ZERO
            income_commitment = HUNDRED if total_expenses > ZERO else ZERO

        status = self.classify_health(
            income_commitment=income_commitment,
            net_balance=net_balance,
            transaction_count=len(scoped),
        )
        return FinancialKPIs(
            transaction_count=len(scoped),
            total_income=total_income,
            total_expenses=total_expenses,
            net_balance=net_balance,
            savings_rate=savings_rate,
            income_commitment=income_commitment,
            health_status=status,
        )

    @staticmethod
    def classify_health(
        *,
        income_commitment: Decimal,
        net_balance: Decimal,
        transaction_count: int = 1,
    ) -> HealthStatus:
        """Classify financial posture cleanly, distinguishing empty ledgers."""
        if transaction_count == 0:
            return HealthStatus.NO_DATA
        if net_balance < ZERO or income_commitment > Decimal("90"):
            return HealthStatus.CRITICAL
        if income_commitment >= Decimal("70"):
            return HealthStatus.WARNING
        if income_commitment >= Decimal("50"):
            return HealthStatus.GOOD
        return HealthStatus.EXCELLENT

    def category_summary(
        self, transactions: list[Transaction] | None = None
    ) -> list[CategoryBreakdown]:
        """Compute signed income, expense, and net totals per category."""
        scoped = self.transactions if transactions is None else transactions
        grouped: dict[str, tuple[str, Decimal, Decimal]] = {}

        for tx in scoped:
            key = normalize_category_key(tx.category)
            label, inc, exp = grouped.get(key, (tx.category, ZERO, ZERO))
            if tx.transaction_type is TransactionType.INCOME:
                inc = quantize_money(inc + tx.amount)
            else:
                exp = quantize_money(exp + tx.amount)
            grouped[key] = (label, inc, exp)

        budget_map = {
            normalize_category_key(b.category): b
            for b in self.evaluate_budgets(transactions=scoped)
        }

        breakdown = [
            CategoryBreakdown(
                category=label,
                income=inc,
                expenses=exp,
                net=quantize_money(inc - exp),
                budget_status=budget_map.get(key),
            )
            for key, (label, inc, exp) in grouped.items()
        ]
        breakdown.sort(key=lambda item: item.category.casefold())
        return breakdown

    def monthly_report(self, year: int, month: int) -> MonthlyReport:
        """Build a complete structured monthly report for the specified year and month."""
        if not (1 <= month <= 12):
            raise ValidationError(f"Month must be between 1 and 12, got {month}.")
        if not (1900 <= year <= 2200):
            raise ValidationError(f"Year out of valid range: {year}.")

        scoped = self.filter_transactions(year=year, month=month)
        return MonthlyReport(
            year=year,
            month=month,
            kpis=self.calculate_kpis(scoped),
            categories=self.category_summary(scoped),
            transactions=scoped,
        )

    def monthly_evolution(
        self, transactions: list[Transaction] | None = None
    ) -> list[tuple[str, Decimal, Decimal]]:
        """Return chronologically sorted (YYYY-MM, income, expenses) tuples."""
        scoped = self.transactions if transactions is None else transactions
        buckets: dict[str, list[Decimal]] = {}
        for tx in scoped:
            month_key = tx.date.strftime("%Y-%m")
            if month_key not in buckets:
                buckets[month_key] = [ZERO, ZERO]
            if tx.transaction_type is TransactionType.INCOME:
                buckets[month_key][0] = quantize_money(buckets[month_key][0] + tx.amount)
            else:
                buckets[month_key][1] = quantize_money(buckets[month_key][1] + tx.amount)

        return [(month, vals[0], vals[1]) for month, vals in sorted(buckets.items())]

    # ------------------------------------------------------------------
    # CSV Import / Export
    # ------------------------------------------------------------------

    def import_csv(self, file_path: Path | str) -> CsvImportResult:
        """Import validated transactions from a signed CSV file into the ledger."""
        result = import_transactions_csv(file_path)
        if result.transactions:
            self.transactions.extend(result.transactions)
            self._sort_transactions()
        return result

    def export_csv(
        self,
        file_path: Path | str,
        transactions: list[Transaction] | None = None,
    ) -> Path:
        """Export transactions to a signed Excel-compatible CSV file."""
        scoped = self.transactions if transactions is None else transactions
        return export_transactions_csv(scoped, file_path)

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _sort_transactions(self) -> None:
        self.transactions.sort(key=lambda t: (t.date, t.id))

    def _resolve_budget_period(
        self, year: int | None, month: int | None
    ) -> tuple[int, int]:
        if year is not None and month is not None:
            return year, month
        if self.transactions:
            latest = max(t.date for t in self.transactions)
            return year or latest.year, month or latest.month
        today = date.today()
        return year or today.year, month or today.month

    def _find_goal_key(self, goal_name: str) -> str | None:
        needle = goal_name.strip().casefold()
        for key in self.goals:
            if key.casefold() == needle:
                return key
        return None
