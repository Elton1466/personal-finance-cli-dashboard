"""Tests for XSS-safe HTML5 reporting, bilingual Rich views, and headless CLI."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from rich.console import Console

from personal_finance.cli.app import FinanceCLI, main, parse_args, run_headless
from personal_finance.cli.i18n import Translator
from personal_finance.cli.views import (
    render_budgets_table,
    render_dashboard,
    render_goals,
    render_kpis_panel,
    render_monthly_report,
    render_transactions_table,
)
from personal_finance.config import AppConfig
from personal_finance.models import TransactionType
from personal_finance.reporting.html_report import CHART_JS_SRI, CHART_JS_URL, generate_html_report
from personal_finance.services.finance_service import FinanceService


class TestHtmlReportSecurityAndFeatures:
    def test_escapes_script_breakout_xss_and_pins_sri(self, tmp_path: Path) -> None:
        service = FinanceService()
        malicious_cat = "</script><script>alert('xss')</script>"
        service.add_transaction(
            description="Attack Test",
            amount="50.00",
            transaction_type=TransactionType.EXPENSE,
            category=malicious_cat,
            tx_date=date(2026, 9, 1),
        )
        out_html = tmp_path / "report.html"
        generate_html_report(service, out_html, language="en")
        content = out_html.read_text(encoding="utf-8")

        assert CHART_JS_URL in content
        assert CHART_JS_SRI in content
        assert 'crossorigin="anonymous"' in content
        # Raw script breakout payload must NEVER appear unescaped.
        assert "</script><script>alert('xss')</script>" not in content
        assert "\\u003c/script\\u003e" in content

    def test_generates_portuguese_report_and_dynamic_palette(self, tmp_path: Path) -> None:
        service = FinanceService()
        for idx in range(12):
            service.add_transaction(
                description=f"Item {idx}",
                amount="100.00",
                transaction_type=TransactionType.EXPENSE,
                category=f"Category {idx}",
                tx_date=date(2026, 9, idx + 1),
            )
        out_html = tmp_path / "report_pt.html"
        generate_html_report(service, out_html, language="pt")
        content = out_html.read_text(encoding="utf-8")

        assert '<html lang="pt-BR">' in content
        assert "Dashboard de Saúde Financeira" in content
        assert "hsl(" in content


class TestRichViewsAndI18n:
    def test_renders_all_views_in_english_and_portuguese(self) -> None:
        service = FinanceService()
        service.add_transaction(
            description="Salary",
            amount="6000.00",
            transaction_type=TransactionType.INCOME,
            category="Income",
            tx_date=date(2026, 9, 5),
        )
        service.add_transaction(
            description="Rent",
            amount="2000.00",
            transaction_type=TransactionType.EXPENSE,
            category="Housing",
            tx_date=date(2026, 9, 7),
        )
        service.set_budget("Housing", "1500.00")
        service.set_goal(name="Reserve", target_amount="1000.00", target_date=date(2027, 1, 1))
        service.add_goal_contribution("Reserve", "1200.00")

        for lang in ("en", "pt"):
            console = Console(record=True, width=120)
            tr = Translator(lang)
            render_transactions_table(console, tr, service.transactions)
            render_kpis_panel(
                console, tr, service.calculate_kpis(), exceeded_budgets=service.get_exceeded_budgets()
            )
            render_dashboard(
                console,
                tr,
                kpis=service.calculate_kpis(),
                transactions=service.transactions,
                budget_statuses=service.evaluate_budgets(),
            )
            render_budgets_table(console, tr, service.evaluate_budgets())
            render_goals(console, tr, list(service.goals.values()), today=date(2026, 9, 10))
            render_monthly_report(console, tr, service.monthly_report(2026, 9))
            output = console.export_text()
            assert "Salary" in output
            assert "Housing" in output
            assert "Reserve" in output

    def test_renders_empty_states_gracefully(self) -> None:
        console = Console(record=True, width=100)
        tr = Translator("en")
        service = FinanceService()
        render_transactions_table(console, tr, [])
        render_budgets_table(console, tr, [])
        render_goals(console, tr, [])
        render_dashboard(
            console,
            tr,
            kpis=service.calculate_kpis(),
            transactions=[],
            budget_statuses=[],
        )
        render_monthly_report(console, tr, service.monthly_report(2026, 9))
        output = console.export_text()
        assert "NO DATA" in output


class TestHeadlessCLI:
    def test_sample_dataset_headless_end_to_end(self, tmp_path: Path) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        sample_csv = repo_root / "data" / "sample_transactions.csv"
        assert sample_csv.exists()

        export_dir = tmp_path / "exports"
        cfg = AppConfig(
            data_file=tmp_path / "ledger.json",
            export_dir=export_dir,
            language="en",
            log_level="WARNING",
        )
        args = parse_args(
            [
                "--import-csv",
                str(sample_csv),
                "--export-html",
                "dashboard.html",
                "--export-csv",
                "out.csv",
                "--summary",
                "--month",
                "2026-09",
            ]
        )
        exit_code = run_headless(args, cfg)
        assert exit_code == 0
        assert (export_dir / "dashboard.html").is_file()
        assert (export_dir / "out.csv").is_file()

    def test_headless_returns_nonzero_on_errors(self, tmp_path: Path) -> None:
        missing_code = main(["--import-csv", str(tmp_path / "missing.csv"), "--summary"])
        assert missing_code == 1

        bad_month_code = main(
            ["--data-file", str(tmp_path / "empty.json"), "--month", "2026-99", "--summary"]
        )
        assert bad_month_code == 1

        corrupted = tmp_path / "broken.json"
        corrupted.write_text("{bad json", encoding="utf-8")
        broken_code = main(["--data-file", str(corrupted), "--summary"])
        assert broken_code == 1


class TestInteractiveCLI:
    def test_interactive_flow_add_goal_language_switch_and_exit(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from personal_finance.storage.json_repository import JsonLedgerRepository

        repo = JsonLedgerRepository(tmp_path / "interactive.json")
        service = FinanceService.from_repository(repo)
        cfg = AppConfig(
            data_file=tmp_path / "interactive.json",
            export_dir=tmp_path,
            language="en",
            log_level="WARNING",
        )
        console = Console(record=True, width=120)
        cli = FinanceCLI(service, cfg, console=console)

        # Simulate:
        # 1 (add tx) -> date, desc, amount, type, category, pause
        # 12 (set budget) -> category, amount, pause
        # 14 (set goal) -> name, target, date, pause
        # 15 (contribute to goal) -> name, amount, pause
        # 16 (view goals) -> pause
        # 17 (switch language to PT-BR) -> pause
        # 3 (view balance) -> pause
        # 0 (exit)
        answers = iter(
            [
                "1",
                "2026-09-05",
                "Salary",
                "5000.00",
                "1",
                "Income",
                "",
                "12",
                "Food",
                "800.00",
                "",
                "14",
                "Reserve",
                "2000.00",
                "2027-01-01",
                "",
                "15",
                "Reserve",
                "500.00",
                "",
                "16",
                "",
                "17",
                "",
                "3",
                "",
                "0",
            ]
        )
        monkeypatch.setattr("personal_finance.cli.app.Prompt.ask", lambda *a, **kw: next(answers))
        monkeypatch.setattr("personal_finance.cli.app.Confirm.ask", lambda *a, **kw: True)

        cli.run()

        assert cli.tr.language == "pt"
        assert len(service.transactions) == 1
        assert service.goals["Reserve"].saved_amount == Decimal("500.00")
        assert (tmp_path / "interactive.json").is_file()
        exported_text = console.export_text()
        assert "Português (PT-BR)" in exported_text

