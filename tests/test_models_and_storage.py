"""Unit tests for domain models, atomic JSON repository, and strict CSV I/O."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from personal_finance.exceptions import CsvImportError, DataLoadError, DataSaveError, ValidationError
from personal_finance.models import Budget, Goal, Transaction, TransactionType
from personal_finance.storage.csv_io import export_transactions_csv, import_transactions_csv
from personal_finance.storage.json_repository import JsonLedgerRepository, LedgerSnapshot


class TestDomainModels:
    def test_transaction_signed_amount_and_validation(self) -> None:
        inc = Transaction(
            description="Salary",
            amount=Decimal("5000.00"),
            transaction_type=TransactionType.INCOME,
            category="Income",
            date=date(2026, 9, 5),
        )
        exp = Transaction(
            description="Rent",
            amount=Decimal("1800.00"),
            transaction_type="despesa",  # type: ignore[arg-type]
            category="Housing",
            date="07-09-2026",  # type: ignore[arg-type]
        )
        assert inc.signed_amount == Decimal("5000.00")
        assert exp.signed_amount == Decimal("-1800.00")
        assert exp.transaction_type is TransactionType.EXPENSE
        assert exp.date == date(2026, 9, 7)

        with pytest.raises(ValidationError):
            Transaction("", Decimal("10"), TransactionType.EXPENSE, "Food", date(2026, 9, 1))
        with pytest.raises(ValidationError):
            Transaction("Coffee", Decimal("0"), TransactionType.EXPENSE, "Food", date(2026, 9, 1))
        with pytest.raises(ValidationError):
            Transaction("Coffee", Decimal("5"), "unknown", "Food", date(2026, 9, 1))  # type: ignore[arg-type]

    def test_goal_progress_and_clamped_remaining(self) -> None:
        goal = Goal(
            name="Emergency Fund",
            target_amount=Decimal("1000.00"),
            target_date=date(2027, 1, 1),
            saved_amount=Decimal("1250.00"),
        )
        assert goal.progress_percent == Decimal("125.00")
        assert goal.remaining_amount == Decimal("0.00")

        with pytest.raises(ValidationError):
            Goal("Bad", Decimal("0"), date(2027, 1, 1))
        with pytest.raises(ValidationError):
            Goal("Bad", Decimal("100"), date(2027, 1, 1), saved_amount=Decimal("-1"))


class TestJsonLedgerRepository:
    def test_atomic_save_and_load_roundtrip(self, tmp_path: Path) -> None:
        ledger_file = tmp_path / "ledger.json"
        repo = JsonLedgerRepository(ledger_file)

        snapshot = LedgerSnapshot(
            transactions=[
                Transaction(
                    id="tx000001",
                    description="Salary",
                    amount=Decimal("6500.00"),
                    transaction_type=TransactionType.INCOME,
                    category="Income",
                    date=date(2026, 9, 5),
                )
            ],
            budgets={"food": Budget(category="Food", limit=Decimal("900.00"))},
            goals={
                "Travel": Goal(
                    name="Travel",
                    target_amount=Decimal("3000.00"),
                    target_date=date(2027, 6, 1),
                    saved_amount=Decimal("500.00"),
                )
            },
        )
        repo.save(snapshot)
        assert ledger_file.exists()

        loaded = repo.load()
        assert len(loaded.transactions) == 1
        assert loaded.transactions[0].id == "tx000001"
        assert loaded.transactions[0].amount == Decimal("6500.00")
        assert loaded.budgets["food"].limit == Decimal("900.00")
        assert loaded.goals["Travel"].saved_amount == Decimal("500.00")

    def test_loads_legacy_v2_schema_with_portuguese_types_and_floats(self, tmp_path: Path) -> None:
        legacy_file = tmp_path / "financas.json"
        legacy_payload = {
            "version": "2.0",
            "transactions": [
                {
                    "description": "Freela",
                    "amount": 1200.5,
                    "type": "receita",
                    "category": "Trabalho",
                    "date": "15-09-2026",
                }
            ],
            "budgets": [{"category": "Alimentação", "amount": 800.0}],
            "goals": [
                {
                    "name": "Reserva",
                    "target_amount": 5000.0,
                    "target_date": "31-12-2026",
                    "saved_amount": 1000.0,
                    "created_at": "01-09-2026 10:30:00",
                }
            ],
        }
        legacy_file.write_text(json.dumps(legacy_payload), encoding="utf-8")

        loaded = JsonLedgerRepository(legacy_file).load()
        assert len(loaded.transactions) == 1
        assert loaded.transactions[0].transaction_type is TransactionType.INCOME
        assert loaded.transactions[0].amount == Decimal("1200.50")
        assert loaded.transactions[0].date == date(2026, 9, 15)
        assert loaded.budgets["alimentação"].limit == Decimal("800.00")
        assert loaded.goals["Reserva"].saved_amount == Decimal("1000.00")

    def test_raises_data_load_error_on_corrupted_json_instead_of_silent_empty(
        self, tmp_path: Path
    ) -> None:
        bad_file = tmp_path / "corrupted.json"
        bad_file.write_text("{corrupted json", encoding="utf-8")

        with pytest.raises(DataLoadError):
            JsonLedgerRepository(bad_file).load()

    def test_does_not_execute_legacy_pickle_dat_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Security regression test: legacy financas.dat must never be unpickled.
        monkeypatch.chdir(tmp_path)
        (tmp_path / "financas.dat").write_bytes(b"malicious-pickle-payload")

        loaded = JsonLedgerRepository(tmp_path / "financas.json").load()
        assert loaded.transactions == []


class TestCsvIO:
    def test_export_and_import_roundtrip_with_formula_sanitization(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "statement.csv"
        txs = [
            Transaction(
                description="=CMD|' /C calc'!A0",
                amount=Decimal("800.00"),
                transaction_type=TransactionType.INCOME,
                category="Sales",
                date=date(2026, 9, 10),
            ),
            Transaction(
                description="Electricity",
                amount=Decimal("200.50"),
                transaction_type=TransactionType.EXPENSE,
                category="Utilities",
                date=date(2026, 9, 12),
            ),
        ]
        written = export_transactions_csv(txs, csv_path)
        raw_csv = written.read_text(encoding="utf-8")
        assert "'=CMD" in raw_csv

        result = import_transactions_csv(written)
        assert result.imported_count == 2
        assert result.rejected_rows == []
        incomes = [t for t in result.transactions if t.transaction_type is TransactionType.INCOME]
        expenses = [t for t in result.transactions if t.transaction_type is TransactionType.EXPENSE]
        assert incomes[0].amount == Decimal("800.00")
        assert expenses[0].amount == Decimal("200.50")

    def test_imports_brazilian_thousands_bom_and_rejects_bad_dates(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "br_statement.csv"
        content = (
            "Data;Descrição;Categoria;Tipo;Valor_Sinal;Valor_Absoluto\n"
            "05-09-2026;Aluguel;Moradia;Débito (-);-1.250,50;1.250,50\n"
            "2026-09-10;Salário;Renda;Crédito (+);+5.000,00;5.000,00\n"
            "invalid-date;Broken Row;Food;Débito (-);-50,00;50,00\n"
            "15-09-2026;Zero Row;Food;Débito (-);0,00;0,00\n"
        )
        csv_path.write_text(content, encoding="utf-8-sig")

        result = import_transactions_csv(csv_path)
        assert result.imported_count == 2
        assert len(result.rejected_rows) == 2
        assert result.rejected_rows[0].line_number == 4
        assert result.rejected_rows[1].line_number == 5
        assert result.transactions[0].amount == Decimal("1250.50")
        assert result.transactions[0].date == date(2026, 9, 5)
        assert result.transactions[1].amount == Decimal("5000.00")
        assert result.transactions[1].date == date(2026, 9, 10)

    def test_rejects_binary_xlsx_and_missing_files(self, tmp_path: Path) -> None:
        with pytest.raises(CsvImportError):
            import_transactions_csv(tmp_path / "missing.csv")

        fake_xlsx = tmp_path / "sheet.xlsx"
        fake_xlsx.write_bytes(b"PK\x03\x04")
        with pytest.raises(CsvImportError):
            import_transactions_csv(fake_xlsx)

        with pytest.raises(DataSaveError):
            export_transactions_csv([], tmp_path / "out.xlsx")
