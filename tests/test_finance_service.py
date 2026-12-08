"""Unit tests for FinanceService business logic, KPIs, monthly budgets, and goals."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from personal_finance.exceptions import NotFoundError, ValidationError
from personal_finance.models import HealthStatus, TransactionType
from personal_finance.services.finance_service import FinanceService
from personal_finance.storage.json_repository import JsonLedgerRepository


class TestFinanceServiceCore:
    def test_exact_decimal_addition_has_no_float_drift(self) -> None:
        service = FinanceService()
        service.add_transaction(
            description="A",
            amount="0.10",
            transaction_type=TransactionType.INCOME,
            category="Misc",
            tx_date=date(2026, 9, 1),
        )
        service.add_transaction(
            description="B",
            amount="0.20",
            transaction_type=TransactionType.INCOME,
            category="Misc",
            tx_date=date(2026, 9, 2),
        )
        kpis = service.calculate_kpis()
        assert kpis.total_income == Decimal("0.30")
        assert kpis.net_balance == Decimal("0.30")

    def test_crud_by_id_and_prefix(self) -> None:
        service = FinanceService()
        tx = service.add_transaction(
            description="Coffee",
            amount="12.50",
            transaction_type=TransactionType.EXPENSE,
            category="Food",
            tx_date=date(2026, 9, 5),
        )

        fetched = service.get_transaction(tx.id[:4])
        assert fetched.id == tx.id

        updated = service.edit_transaction(
            tx.id,
            description="Specialty Coffee",
            amount="18.00",
            category="Dining",
            tx_date=date(2026, 9, 6),
        )
        assert updated.description == "Specialty Coffee"
        assert updated.amount == Decimal("18.00")
        assert updated.category == "Dining"
        assert updated.date == date(2026, 9, 6)

        removed = service.remove_transaction(tx.id)
        assert removed.id == tx.id
        assert service.transactions == []

        with pytest.raises(NotFoundError):
            service.get_transaction("nonexistent")

    def test_partial_date_and_combined_filters(self) -> None:
        service = FinanceService()
        service.add_transaction(
            description="Jan Salary",
            amount="5000",
            transaction_type=TransactionType.INCOME,
            category="Income",
            tx_date=date(2026, 1, 5),
        )
        service.add_transaction(
            description="Feb Rent",
            amount="1500",
            transaction_type=TransactionType.EXPENSE,
            category="Housing",
            tx_date=date(2026, 2, 10),
        )
        service.add_transaction(
            description="Mar Rent",
            amount="1500",
            transaction_type=TransactionType.EXPENSE,
            category="housing",
            tx_date=date(2026, 3, 10),
        )

        # Single-sided bounds must work (regression test for old start_date-only bug).
        from_feb = service.filter_transactions(start_date=date(2026, 2, 1))
        assert len(from_feb) == 2

        until_feb = service.filter_transactions(end_date=date(2026, 2, 28))
        assert len(until_feb) == 2

        housing = service.filter_transactions(category="HOUSING", transaction_type=TransactionType.EXPENSE)
        assert len(housing) == 2


class TestBudgetsGoalsAndReports:
    def test_budgets_are_monthly_scoped_and_case_insensitive(self) -> None:
        service = FinanceService()
        service.set_budget("Food", "500.00")
        service.set_budget("food", "600.00")  # Must update existing case-insensitively
        assert len(service.budgets) == 1

        service.add_transaction(
            description="Aug Groceries",
            amount="450.00",
            transaction_type=TransactionType.EXPENSE,
            category="FOOD",
            tx_date=date(2026, 8, 15),
        )
        service.add_transaction(
            description="Sep Groceries",
            amount="350.00",
            transaction_type=TransactionType.EXPENSE,
            category="Food",
            tx_date=date(2026, 9, 15),
        )

        # Monthly evaluation for September must see 350.00 (NOT 800.00 cumulative).
        sep_statuses = service.evaluate_budgets(year=2026, month=9)
        assert len(sep_statuses) == 1
        assert sep_statuses[0].spent == Decimal("350.00")
        assert not sep_statuses[0].is_exceeded

        # Monthly report includes matching budget status case-insensitively.
        report = service.monthly_report(2026, 9)
        assert report.categories[0].budget_status is not None
        assert report.categories[0].budget_status.remaining == Decimal("250.00")

    def test_goals_lifecycle_and_contributions(self) -> None:
        service = FinanceService()
        service.set_goal(name="Emergency Fund", target_amount="1000.00", target_date=date(2027, 1, 1))
        updated = service.add_goal_contribution("emergency fund", "400.00")
        assert updated.saved_amount == Decimal("400.00")
        assert updated.progress_percent == Decimal("40.00")

        with pytest.raises(NotFoundError):
            service.add_goal_contribution("Unknown Goal", "100.00")

    def test_health_status_tiers_including_no_data(self) -> None:
        service = FinanceService()
        # Regression test: empty ledger must be NO_DATA, not EXCELLENT.
        empty_kpis = service.calculate_kpis()
        assert empty_kpis.health_status is HealthStatus.NO_DATA

        assert (
            service.classify_health(income_commitment=Decimal("30"), net_balance=Decimal("1000"))
            is HealthStatus.EXCELLENT
        )
        assert (
            service.classify_health(income_commitment=Decimal("55"), net_balance=Decimal("500"))
            is HealthStatus.GOOD
        )
        assert (
            service.classify_health(income_commitment=Decimal("75"), net_balance=Decimal("200"))
            is HealthStatus.WARNING
        )
        assert (
            service.classify_health(income_commitment=Decimal("95"), net_balance=Decimal("50"))
            is HealthStatus.CRITICAL
        )
        assert (
            service.classify_health(income_commitment=Decimal("40"), net_balance=Decimal("-10"))
            is HealthStatus.CRITICAL
        )

    def test_category_summary_computes_signed_net_not_unsigned_sum(self) -> None:
        service = FinanceService()
        service.add_transaction(
            description="Refund",
            amount="200.00",
            transaction_type=TransactionType.INCOME,
            category="Shopping",
            tx_date=date(2026, 9, 10),
        )
        service.add_transaction(
            description="Purchase",
            amount="500.00",
            transaction_type=TransactionType.EXPENSE,
            category="Shopping",
            tx_date=date(2026, 9, 12),
        )
        summary = service.category_summary()
        assert len(summary) == 1
        assert summary[0].income == Decimal("200.00")
        assert summary[0].expenses == Decimal("500.00")
        assert summary[0].net == Decimal("-300.00")

    def test_monthly_report_validation_and_repository_roundtrip(self, tmp_path: Path) -> None:
        repo = JsonLedgerRepository(tmp_path / "ledger.json")
        service = FinanceService.from_repository(repo)
        service.add_transaction(
            description="Salary",
            amount="5000",
            transaction_type=TransactionType.INCOME,
            category="Income",
            tx_date=date(2026, 9, 1),
        )
        service.save()

        reloaded = FinanceService.from_repository(repo)
        assert len(reloaded.transactions) == 1
        assert reloaded.monthly_evolution() == [("2026-09", Decimal("5000.00"), Decimal("0.00"))]

        with pytest.raises(ValidationError):
            reloaded.monthly_report(2026, 13)
