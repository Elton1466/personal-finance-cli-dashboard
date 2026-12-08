"""Interactive Rich CLI application and headless automation entrypoint."""

from __future__ import annotations

import argparse
import logging
import webbrowser
from datetime import date
from decimal import Decimal
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.text import Text

from personal_finance.cli.i18n import Translator
from personal_finance.cli.views import (
    render_budgets_table,
    render_dashboard,
    render_goals,
    render_kpis_panel,
    render_monthly_report,
    render_transactions_table,
)
from personal_finance.config import AppConfig, configure_logging
from personal_finance.exceptions import FinanceError, ValidationError
from personal_finance.models import TransactionType
from personal_finance.reporting.html_report import generate_html_report
from personal_finance.services.finance_service import FinanceService
from personal_finance.storage.json_repository import JsonLedgerRepository
from personal_finance.validators import parse_date, parse_decimal_amount

logger = logging.getLogger(__name__)


def _resolve_export_path(raw_path: str, export_dir: Path) -> Path:
    """Resolve relative output paths inside ``FINANCE_EXPORT_DIR`` while preserving explicit paths."""
    candidate = Path(raw_path)
    if candidate.is_absolute() or candidate.parent != Path("."):
        return candidate
    return export_dir / candidate


class FinanceCLI:
    """Interactive Rich-based terminal controller with EN / PT-BR language toggle."""

    def __init__(
        self,
        service: FinanceService,
        config: AppConfig,
        *,
        console: Console | None = None,
    ) -> None:
        self.service = service
        self.config = config
        self.console = console or Console()
        self.tr = Translator(config.language)
        self.running = True

    def run(self) -> None:
        """Execute main interactive loop."""
        while self.running:
            try:
                self._show_main_menu()
                choice = Prompt.ask(self.tr.t("choose_option"), default="0").strip()
                self._dispatch(choice)
            except KeyboardInterrupt:
                self._exit_app()
            except FinanceError as exc:
                self.console.print(f"[bold red]{exc}[/bold red]")
                Prompt.ask(f"\n{self.tr.t('press_enter')}", default="")

    def _show_main_menu(self) -> None:
        self.console.clear()
        lang_tag = "EN" if self.tr.language == "en" else "PT-BR"
        self.console.print(
            Panel(
                Text(self.tr.t("app_title"), justify="center", style="bold cyan"),
                subtitle=f"{self.tr.t('app_subtitle')} [{lang_tag}]",
            )
        )
        items = [
            ("1", self.tr.t("menu_add_tx"), "white"),
            ("2", self.tr.t("menu_list_tx"), "white"),
            ("3", self.tr.t("menu_balance"), "white"),
            ("4", self.tr.t("menu_dashboard"), "bold yellow"),
            ("5", self.tr.t("menu_filter_cat"), "white"),
            ("6", self.tr.t("menu_filter_date"), "white"),
            ("7", self.tr.t("menu_monthly"), "white"),
            ("8", self.tr.t("menu_edit_tx"), "white"),
            ("9", self.tr.t("menu_remove_tx"), "white"),
            ("10", self.tr.t("menu_export_csv"), "cyan"),
            ("11", self.tr.t("menu_import_csv"), "cyan"),
            ("12", self.tr.t("menu_set_budget"), "white"),
            ("13", self.tr.t("menu_view_budgets"), "white"),
            ("14", self.tr.t("menu_set_goal"), "white"),
            ("15", self.tr.t("menu_add_goal"), "white"),
            ("16", self.tr.t("menu_view_goals"), "white"),
            ("17", self.tr.t("menu_language"), "magenta"),
            ("0", self.tr.t("menu_exit"), "red"),
        ]
        for key, label, style in items:
            self.console.print(f"[{style}]{key:>2}. {label}[/{style}]")

    def _dispatch(self, choice: str) -> None:
        handlers = {
            "1": self._add_transaction,
            "2": self._view_transactions,
            "3": self._view_balance,
            "4": self._dashboard_menu,
            "5": self._filter_by_category,
            "6": self._filter_by_date,
            "7": self._monthly_report,
            "8": self._edit_transaction,
            "9": self._remove_transaction,
            "10": self._export_csv,
            "11": self._import_csv,
            "12": self._set_budget,
            "13": self._view_budgets,
            "14": self._set_goal,
            "15": self._add_goal_contribution,
            "16": self._view_goals,
            "17": self._switch_language,
            "0": self._exit_app,
        }
        handler = handlers.get(choice)
        if handler is None:
            self.console.print(f"[red]{self.tr.t('invalid_option')}[/red]")
            Prompt.ask(f"\n{self.tr.t('press_enter')}", default="")
            return
        handler()

    def _pause(self) -> None:
        Prompt.ask(f"\n{self.tr.t('press_enter')}", default="")

    def _prompt_amount(self, prompt_label: str, *, allow_blank: bool = False) -> Decimal | None:
        while True:
            raw = Prompt.ask(prompt_label, default="").strip()
            if allow_blank and not raw:
                return None
            try:
                return parse_decimal_amount(raw, allow_negative=False, allow_zero=False)
            except ValidationError as exc:
                self.console.print(f"[red]{exc}[/red]")

    def _prompt_date(
        self,
        prompt_label: str,
        *,
        default_today: bool = False,
        allow_blank: bool = False,
        allow_future: bool = True,
    ) -> date | None:
        while True:
            raw = Prompt.ask(prompt_label, default="").strip()
            if not raw:
                if default_today:
                    return date.today()
                if allow_blank:
                    return None
            try:
                return parse_date(raw, allow_future=allow_future)
            except ValidationError as exc:
                self.console.print(f"[red]{exc}[/red]")

    def _prompt_type(self, *, allow_blank: bool = False) -> TransactionType | None:
        while True:
            raw = Prompt.ask(self.tr.t("prompt_type"), default="").strip().lower()
            if allow_blank and not raw:
                return None
            if raw == "1":
                return TransactionType.INCOME
            if raw == "2":
                return TransactionType.EXPENSE
            try:
                return TransactionType.parse(raw)
            except ValidationError as exc:
                self.console.print(f"[red]{exc}[/red]")

    def _add_transaction(self) -> None:
        tx_date = self._prompt_date(self.tr.t("prompt_date"), default_today=True, allow_future=True)
        description = Prompt.ask(self.tr.t("prompt_description")).strip()
        amount = self._prompt_amount(self.tr.t("prompt_amount"))
        tx_type = self._prompt_type()
        category = Prompt.ask(self.tr.t("prompt_category")).strip()

        if tx_date is None or amount is None or tx_type is None:
            return
        tx = self.service.add_transaction(
            description=description,
            amount=amount,
            transaction_type=tx_type,
            category=category,
            tx_date=tx_date,
        )
        self.service.save()
        self.console.print(f"[green]{self.tr.t('tx_added', tx_id=tx.id)}[/green]")
        self._pause()

    def _view_transactions(self) -> None:
        render_transactions_table(self.console, self.tr, self.service.transactions)
        self._pause()

    def _view_balance(self) -> None:
        kpis = self.service.calculate_kpis()
        exceeded = self.service.get_exceeded_budgets()
        render_kpis_panel(self.console, self.tr, kpis, exceeded_budgets=exceeded)
        self._pause()

    def _dashboard_menu(self) -> None:
        while True:
            self.console.clear()
            self.console.print(
                Panel(Text(self.tr.t("dash_menu_title"), justify="center", style="bold cyan"))
            )
            self.console.print(f" [1] {self.tr.t('dash_opt_all')}")
            self.console.print(f" [2] {self.tr.t('dash_opt_cat')}")
            self.console.print(f" [3] {self.tr.t('dash_opt_date')}")
            self.console.print(f" [4] {self.tr.t('dash_opt_html')}")
            self.console.print(f" [0] {self.tr.t('dash_opt_back')}\n")

            opt = Prompt.ask(self.tr.t("choose_option"), choices=["1", "2", "3", "4", "0"], default="1")
            if opt == "0":
                return
            if opt == "1":
                scoped = self.service.transactions
                render_dashboard(
                    self.console,
                    self.tr,
                    kpis=self.service.calculate_kpis(scoped),
                    transactions=scoped,
                    budget_statuses=self.service.evaluate_budgets(),
                )
                self._pause()
            elif opt == "2":
                cat = Prompt.ask(self.tr.t("prompt_category")).strip()
                scoped = self.service.filter_transactions(category=cat)
                render_dashboard(
                    self.console,
                    self.tr,
                    kpis=self.service.calculate_kpis(scoped),
                    transactions=scoped,
                    budget_statuses=self.service.evaluate_budgets(transactions=scoped),
                )
                self._pause()
            elif opt == "3":
                start = self._prompt_date(self.tr.t("prompt_start_date"), allow_blank=True)
                end = self._prompt_date(self.tr.t("prompt_end_date"), allow_blank=True)
                scoped = self.service.filter_transactions(start_date=start, end_date=end)
                render_dashboard(
                    self.console,
                    self.tr,
                    kpis=self.service.calculate_kpis(scoped),
                    transactions=scoped,
                    budget_statuses=self.service.evaluate_budgets(transactions=scoped),
                )
                self._pause()
            elif opt == "4":
                out_path = _resolve_export_path("dashboard.html", self.config.export_dir)
                generated = generate_html_report(
                    self.service, out_path, language=self.tr.language
                )
                self.console.print(f"[green]{self.tr.t('html_generated', path=generated)}[/green]")
                try:
                    webbrowser.open(generated.resolve().as_uri())
                except Exception as exc:
                    logger.debug("Could not launch browser automatically: %s", exc)
                self._pause()

    def _filter_by_category(self) -> None:
        categories = self.service.list_categories()
        if not categories:
            self.console.print(f"[yellow]{self.tr.t('no_transactions')}[/yellow]")
            self._pause()
            return
        for idx, cat in enumerate(categories, start=1):
            self.console.print(f" {idx}. {cat}")
        raw = Prompt.ask(self.tr.t("prompt_category")).strip()
        selected = categories[int(raw) - 1] if raw.isdigit() and 1 <= int(raw) <= len(categories) else raw
        scoped = self.service.filter_transactions(category=selected)
        render_kpis_panel(self.console, self.tr, self.service.calculate_kpis(scoped))
        render_transactions_table(self.console, self.tr, scoped)
        self._pause()

    def _filter_by_date(self) -> None:
        start = self._prompt_date(self.tr.t("prompt_start_date"), allow_blank=True)
        end = self._prompt_date(self.tr.t("prompt_end_date"), allow_blank=True)
        scoped = self.service.filter_transactions(start_date=start, end_date=end)
        render_kpis_panel(self.console, self.tr, self.service.calculate_kpis(scoped))
        render_transactions_table(self.console, self.tr, scoped)
        self._pause()

    def _monthly_report(self) -> None:
        raw_year = Prompt.ask(self.tr.t("prompt_year")).strip()
        raw_month = Prompt.ask(self.tr.t("prompt_month")).strip()
        if not raw_year.isdigit() or not raw_month.isdigit():
            raise ValidationError("Year and month must be numeric.")
        report = self.service.monthly_report(int(raw_year), int(raw_month))
        render_monthly_report(self.console, self.tr, report)
        self._pause()

    def _edit_transaction(self) -> None:
        render_transactions_table(self.console, self.tr, self.service.transactions)
        if not self.service.transactions:
            self._pause()
            return
        tx_id = Prompt.ask(self.tr.t("prompt_tx_id")).strip()
        existing = self.service.get_transaction(tx_id)
        self.console.print(f"[dim]{self.tr.t('keep_current_hint')}[/dim]")
        new_desc = Prompt.ask(f"{self.tr.t('prompt_description')} [{existing.description}]", default="").strip()
        new_amount = self._prompt_amount(
            f"{self.tr.t('prompt_amount')} [{existing.amount:.2f}]", allow_blank=True
        )
        new_type = self._prompt_type(allow_blank=True)
        new_cat = Prompt.ask(f"{self.tr.t('prompt_category')} [{existing.category}]", default="").strip()
        new_date = self._prompt_date(
            f"{self.tr.t('prompt_date')} [{existing.date.isoformat()}]", allow_blank=True
        )
        updated = self.service.edit_transaction(
            existing.id,
            description=new_desc or None,
            amount=new_amount,
            transaction_type=new_type,
            category=new_cat or None,
            tx_date=new_date,
        )
        self.service.save()
        self.console.print(f"[green]{self.tr.t('tx_updated', tx_id=updated.id)}[/green]")
        self._pause()

    def _remove_transaction(self) -> None:
        render_transactions_table(self.console, self.tr, self.service.transactions)
        if not self.service.transactions:
            self._pause()
            return
        tx_id = Prompt.ask(self.tr.t("prompt_tx_id")).strip()
        existing = self.service.get_transaction(tx_id)
        if Confirm.ask(f"{self.tr.t('prompt_confirm_remove')} '{existing.id}' ({existing.description})?"):
            self.service.remove_transaction(existing.id)
            self.service.save()
            self.console.print(f"[green]{self.tr.t('tx_removed', tx_id=existing.id)}[/green]")
        self._pause()

    def _export_csv(self) -> None:
        default_name = f"transactions_{date.today().strftime('%Y%m%d')}.csv"
        raw_path = Prompt.ask(self.tr.t("prompt_filename"), default=default_name).strip()
        target = _resolve_export_path(raw_path or default_name, self.config.export_dir)
        written = self.service.export_csv(target)
        self.console.print(
            f"[green]{self.tr.t('csv_exported', count=len(self.service.transactions), path=written)}[/green]"
        )
        self._pause()

    def _import_csv(self) -> None:
        raw_path = Prompt.ask(self.tr.t("prompt_filename")).strip()
        result = self.service.import_csv(raw_path)
        self.service.save()
        self.console.print(
            f"[green]{self.tr.t('csv_imported', imported=result.imported_count, path=raw_path, rejected=len(result.rejected_rows))}[/green]"
        )
        for err in result.rejected_rows[:5]:
            self.console.print(f"  [yellow]Line {err.line_number}: {err.reason}[/yellow]")
        self._pause()

    def _set_budget(self) -> None:
        category = Prompt.ask(self.tr.t("prompt_category")).strip()
        limit = self._prompt_amount(self.tr.t("prompt_amount"))
        if limit is None:
            return
        budget = self.service.set_budget(category, limit)
        self.service.save()
        self.console.print(
            f"[green]{self.tr.t('budget_saved', category=budget.category, limit=self.tr.money(budget.limit))}[/green]"
        )
        self._pause()

    def _view_budgets(self) -> None:
        render_budgets_table(self.console, self.tr, self.service.evaluate_budgets())
        self._pause()

    def _set_goal(self) -> None:
        name = Prompt.ask(self.tr.t("prompt_goal_name")).strip()
        target_amount = self._prompt_amount(self.tr.t("prompt_goal_target"))
        target_date = self._prompt_date(self.tr.t("prompt_goal_date"), allow_future=True)
        if target_amount is None or target_date is None:
            return
        goal = self.service.set_goal(name=name, target_amount=target_amount, target_date=target_date)
        self.service.save()
        self.console.print(f"[green]{self.tr.t('goal_saved', name=goal.name)}[/green]")
        self._pause()

    def _add_goal_contribution(self) -> None:
        render_goals(self.console, self.tr, list(self.service.goals.values()))
        if not self.service.goals:
            self._pause()
            return
        name = Prompt.ask(self.tr.t("prompt_goal_name")).strip()
        amount = self._prompt_amount(self.tr.t("prompt_goal_contrib"))
        if amount is None:
            return
        goal = self.service.add_goal_contribution(name, amount)
        self.service.save()
        self.console.print(
            f"[green]{self.tr.t('goal_contributed', amount=self.tr.money(amount), name=goal.name, saved=self.tr.money(goal.saved_amount), target=self.tr.money(goal.target_amount))}[/green]"
        )
        self._pause()

    def _view_goals(self) -> None:
        render_goals(self.console, self.tr, list(self.service.goals.values()))
        self._pause()

    def _switch_language(self) -> None:
        next_lang = "pt" if self.tr.language == "en" else "en"
        self.tr = Translator(next_lang)
        self.console.print(f"[cyan]{self.tr.t('lang_switched')}[/cyan]")
        self._pause()

    def _exit_app(self) -> None:
        if Confirm.ask(self.tr.t("prompt_confirm_exit"), default=True):
            self.service.save()
            self.console.print(f"[green]{self.tr.t('saved_goodbye', path=self.config.data_file)}[/green]")
            self.running = False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for headless automation and interactive launch."""
    parser = argparse.ArgumentParser(
        prog="pfinance",
        description="Personal Finance CLI & Financial Health Dashboard",
    )
    parser.add_argument(
        "--import-csv",
        dest="import_csv",
        help="Import transactions from a signed CSV file in headless mode.",
    )
    parser.add_argument(
        "--export-html",
        dest="export_html",
        help="Generate an HTML5 Chart.js dashboard report at the given path.",
    )
    parser.add_argument(
        "--export-csv",
        dest="export_csv",
        help="Export ledger transactions to a signed CSV file.",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print KPI summary metrics to stdout and exit.",
    )
    parser.add_argument(
        "--data-file",
        dest="data_file",
        help="Path to the JSON ledger file (overrides FINANCE_DATA_FILE).",
    )
    parser.add_argument(
        "--lang",
        choices=["en", "pt"],
        help="UI and report language ('en' or 'pt', overrides FINANCE_LANG).",
    )
    parser.add_argument(
        "--month",
        help="Optional YYYY-MM filter for headless summary/export.",
    )
    return parser.parse_args(argv)


def _parse_month_filter(raw_month: str | None) -> tuple[int | None, int | None]:
    if not raw_month:
        return None, None
    parts = raw_month.strip().split("-")
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        raise ValidationError(f"Invalid --month '{raw_month}'. Expected format YYYY-MM.")
    year, month = int(parts[0]), int(parts[1])
    if not (1 <= month <= 12):
        raise ValidationError(f"Invalid month '{month}' in --month '{raw_month}'.")
    return year, month


def run_headless(args: argparse.Namespace, config: AppConfig) -> int:
    """Execute non-interactive CLI pipeline (CSV import, HTML/CSV export, KPI summary)."""
    tr = Translator(config.language)
    console = Console()
    try:
        if args.import_csv:
            service = FinanceService()
            result = service.import_csv(args.import_csv)
            console.print(
                f"[green]{tr.t('csv_imported', imported=result.imported_count, path=args.import_csv, rejected=len(result.rejected_rows))}[/green]"
            )
        else:
            repo = JsonLedgerRepository(config.data_file)
            service = FinanceService.from_repository(repo)

        year_filter, month_filter = _parse_month_filter(getattr(args, "month", None))
        scoped = service.filter_transactions(year=year_filter, month=month_filter)

        if args.export_html:
            out_html = _resolve_export_path(args.export_html, config.export_dir)
            generated = generate_html_report(
                service,
                out_html,
                transactions=scoped,
                language=config.language,
            )
            console.print(f"[green]{tr.t('html_generated', path=generated)}[/green]")

        if getattr(args, "export_csv", None):
            out_csv = _resolve_export_path(args.export_csv, config.export_dir)
            written = service.export_csv(out_csv, transactions=scoped)
            console.print(
                f"[green]{tr.t('csv_exported', count=len(scoped), path=written)}[/green]"
            )

        if args.summary:
            kpis = service.calculate_kpis(scoped)
            status_title, _, _ = tr.health_label(kpis.health_status)
            console.print(
                f"Transactions: {kpis.transaction_count} | "
                f"Income: {kpis.total_income:.2f} | "
                f"Expenses: {kpis.total_expenses:.2f} | "
                f"Net Balance: {kpis.net_balance:.2f} | "
                f"Savings Rate: {kpis.savings_rate:.1f}% | "
                f"Status: {status_title}"
            )
        return 0
    except FinanceError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        logger.error("Headless execution failed: %s", exc)
        return 1


def main(argv: list[str] | None = None) -> int:
    """Primary console entrypoint for both headless and interactive modes."""
    args = parse_args(argv)
    config = AppConfig.from_env(
        data_file_override=args.data_file,
        language_override=args.lang,
    )
    configure_logging(config.log_level)

    is_headless = bool(
        args.import_csv or args.export_html or getattr(args, "export_csv", None) or args.summary
    )
    if is_headless:
        return run_headless(args, config)

    try:
        repo = JsonLedgerRepository(config.data_file)
        service = FinanceService.from_repository(repo)
    except FinanceError as exc:
        Console().print(f"[bold red]Fatal startup error: {exc}[/bold red]")
        return 1

    app = FinanceCLI(service, config)
    app.run()
    return 0
