"""Rich terminal presentation views decoupled from business logic."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from personal_finance.cli.i18n import Translator
from personal_finance.models import (
    BudgetStatus,
    FinancialKPIs,
    Goal,
    MonthlyReport,
    Transaction,
    TransactionType,
)


def render_transactions_table(
    console: Console,
    tr: Translator,
    transactions: list[Transaction],
) -> None:
    """Display transactions in a structured Rich table including unique IDs."""
    if not transactions:
        console.print(f"[yellow]{tr.t('no_transactions')}[/yellow]")
        return

    table = Table(expand=True, show_lines=False)
    table.add_column(tr.t("col_id"), style="dim cyan", width=10)
    table.add_column(tr.t("col_date"), width=12)
    table.add_column(tr.t("col_description"), ratio=2)
    table.add_column(tr.t("col_amount"), justify="right", width=16)
    table.add_column(tr.t("col_type"), width=12)
    table.add_column(tr.t("col_category"), ratio=1)

    for tx in transactions:
        is_income = tx.transaction_type is TransactionType.INCOME
        style = "green" if is_income else "red"
        prefix = "+" if is_income else "-"
        type_label = tr.t("type_income") if is_income else tr.t("type_expense")
        table.add_row(
            tx.id,
            tx.date.isoformat(),
            tx.description,
            f"[{style}]{prefix}{tr.money(tx.amount)}[/{style}]",
            type_label,
            tx.category,
        )

    console.print(table)


def render_kpis_panel(
    console: Console,
    tr: Translator,
    kpis: FinancialKPIs,
    exceeded_budgets: list[BudgetStatus] | None = None,
) -> None:
    """Render health diagnosis panel and KPI summary table."""
    title, style, desc = tr.health_label(kpis.health_status)
    info = (
        f"[bold]{tr.t('col_status')}:[/] [{style}]{title}[/]\n"
        f"{desc}\n"
        f"[bold]{tr.t('kpi_commitment')}:[/] {kpis.income_commitment:.1f}%\n"
        f"[bold]{tr.t('kpi_savings_rate')}:[/] {kpis.savings_rate:.1f}%"
    )
    console.print(Panel(info, title=tr.t("dash_health_panel"), border_style=style))

    table = Table(title=tr.t("dash_kpi_table"), expand=True)
    table.add_column(tr.t("col_metric"), style="cyan")
    table.add_column(tr.t("col_value"), justify="right")
    table.add_column(tr.t("col_sign"), justify="center", width=6)

    table.add_row(tr.t("kpi_income"), tr.money(kpis.total_income), "[green]+[/green]")
    table.add_row(tr.t("kpi_expenses"), tr.money(kpis.total_expenses), "[red]-[/red]")
    bal_style = "green" if kpis.net_balance >= Decimal("0.00") else "red"
    bal_sign = "+" if kpis.net_balance >= Decimal("0.00") else "-"
    table.add_row(
        tr.t("kpi_balance"),
        tr.money(kpis.net_balance),
        f"[{bal_style}]{bal_sign}[/{bal_style}]",
    )
    console.print(table)

    if exceeded_budgets:
        console.print(f"\n[bold red]{tr.t('exceeded_budgets_warn')}[/bold red]")
        for status in exceeded_budgets:
            console.print(
                f"  • [bold]{status.category}[/bold]: {tr.money(status.spent)} / "
                f"{tr.money(status.limit)} (+{tr.money(status.exceeded_by)})"
            )


def render_dashboard(
    console: Console,
    tr: Translator,
    *,
    kpis: FinancialKPIs,
    transactions: list[Transaction],
    budget_statuses: list[BudgetStatus],
) -> None:
    """Render the full interactive terminal financial health dashboard."""
    console.print(
        Panel(
            Text(tr.t("dash_title"), justify="center", style="bold cyan"),
            subtitle=tr.t("dash_subtitle"),
        )
    )
    render_kpis_panel(console, tr, kpis)

    expenses_by_cat: dict[str, Decimal] = {}
    for tx in transactions:
        if tx.transaction_type is TransactionType.EXPENSE:
            expenses_by_cat[tx.category] = expenses_by_cat.get(tx.category, Decimal("0.00")) + tx.amount

    if expenses_by_cat:
        max_expense = max(expenses_by_cat.values())
        total_expenses = kpis.total_expenses if kpis.total_expenses > Decimal("0.00") else Decimal("1.00")
        max_bar = 28

        chart_table = Table(title=tr.t("dash_cat_dist"), expand=True)
        chart_table.add_column(tr.t("col_category"), width=20)
        chart_table.add_column(tr.t("col_chart"), width=32)
        chart_table.add_column(tr.t("col_value"), justify="right", width=16)
        chart_table.add_column(tr.t("col_share"), justify="right", width=10)

        for cat, val in sorted(expenses_by_cat.items(), key=lambda x: x[1], reverse=True):
            bar_len = int((val / max_expense) * max_bar) if max_expense > Decimal("0.00") else 0
            bar = "█" * bar_len
            pct = (val / total_expenses) * Decimal("100")
            chart_table.add_row(cat, f"[red]{bar}[/red]", tr.money(val), f"{pct:.1f}%")
        console.print(chart_table)
    else:
        console.print(f"[yellow]{tr.t('no_expenses_period')}[/yellow]")

    if budget_statuses:
        render_budgets_table(console, tr, budget_statuses)


def render_budgets_table(
    console: Console,
    tr: Translator,
    statuses: list[BudgetStatus],
) -> None:
    """Render monthly category budget progress bars."""
    if not statuses:
        console.print(f"[yellow]{tr.t('no_budgets')}[/yellow]")
        return

    table = Table(title=tr.t("dash_budgets"), expand=True)
    table.add_column(tr.t("col_category"))
    table.add_column(tr.t("col_limit"), justify="right")
    table.add_column(tr.t("col_spent"), justify="right")
    table.add_column(tr.t("col_remaining"), justify="right")
    table.add_column(tr.t("col_progress"), width=28)
    table.add_column(tr.t("col_status"), justify="center")

    for status in statuses:
        clamped = min(Decimal("100"), status.consumption_percent)
        filled = int(clamped / Decimal("5"))
        bar = "█" * filled + "░" * (20 - filled)
        color = "red" if status.is_exceeded else "green"
        label = tr.t("status_exceeded") if status.is_exceeded else tr.t("status_ok")
        table.add_row(
            status.category,
            tr.money(status.limit),
            tr.money(status.spent),
            tr.money(status.remaining),
            f"[{color}]{bar}[/{color}] {status.consumption_percent:.0f}%",
            f"[{color}]{label}[/{color}]",
        )

    console.print(table)


def render_goals(
    console: Console,
    tr: Translator,
    goals: list[Goal],
    *,
    today: date | None = None,
) -> None:
    """Render savings goals with clamped 20-char progress bars."""
    if not goals:
        console.print(f"[yellow]{tr.t('no_goals')}[/yellow]")
        return

    ref_today = today or date.today()
    for goal in sorted(goals, key=lambda g: g.target_date):
        pct = goal.progress_percent
        clamped = min(Decimal("100"), max(Decimal("0"), pct))
        filled = int(clamped / Decimal("5"))
        bar = "█" * filled + "░" * (20 - filled)
        days_left = (goal.target_date - ref_today).days
        color = "green" if pct >= Decimal("100") else "cyan"

        body = (
            f"[{color}]{bar}[/{color}] {pct:.1f}%\n"
            + tr.t(
                "goal_progress_line",
                saved=tr.money(goal.saved_amount),
                target=tr.money(goal.target_amount),
                remaining=tr.money(goal.remaining_amount),
                deadline=goal.target_date.isoformat(),
                days=days_left,
            )
        )
        console.print(Panel(body, title=f"[bold]{goal.name}[/bold]", border_style=color))


def render_monthly_report(
    console: Console,
    tr: Translator,
    report: MonthlyReport,
) -> None:
    """Render structured monthly summary and category breakdown."""
    console.print(
        Panel(
            Text(
                tr.t("report_title", month=report.month, year=report.year),
                justify="center",
                style="bold cyan",
            )
        )
    )
    if not report.transactions:
        console.print(f"[yellow]{tr.t('no_transactions')}[/yellow]")
        return

    render_kpis_panel(console, tr, report.kpis)

    cat_table = Table(expand=True)
    cat_table.add_column(tr.t("col_category"))
    cat_table.add_column(tr.t("kpi_income"), justify="right")
    cat_table.add_column(tr.t("kpi_expenses"), justify="right")
    cat_table.add_column(tr.t("kpi_balance"), justify="right")
    cat_table.add_column(tr.t("col_status"), justify="center")

    for cat in report.categories:
        status_cell = "-"
        if cat.budget_status is not None:
            if cat.budget_status.is_exceeded:
                status_cell = f"[red]{tr.t('status_exceeded')} (+{tr.money(cat.budget_status.exceeded_by)})[/red]"
            else:
                status_cell = f"[green]{tr.t('status_ok')} ({tr.money(cat.budget_status.remaining)})[/green]"

        net_color = "green" if cat.net >= Decimal("0.00") else "red"
        cat_table.add_row(
            cat.category,
            f"[green]{tr.money(cat.income)}[/green]",
            f"[red]{tr.money(cat.expenses)}[/red]",
            f"[{net_color}]{tr.money(cat.net)}[/{net_color}]",
            status_cell,
        )

    console.print(cat_table)
