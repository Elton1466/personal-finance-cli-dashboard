"""Safe HTML5 Chart.js report generator with pinned SRI and XSS-proof JSON embedding."""

from __future__ import annotations

import html
import json
import logging
from decimal import Decimal
from pathlib import Path

from personal_finance.cli.i18n import Translator
from personal_finance.exceptions import DataSaveError
from personal_finance.models import Transaction, TransactionType
from personal_finance.services.finance_service import FinanceService

logger = logging.getLogger(__name__)

CHART_JS_VERSION = "4.4.7"
CHART_JS_URL = f"https://cdn.jsdelivr.net/npm/chart.js@{CHART_JS_VERSION}/dist/chart.umd.min.js"
CHART_JS_SRI = "sha384-vsrfeLOOY6KuIYKDlmVH5UiBmgIdB1oEf7p01YgWHuqmOHfZr374+odEv96n9tNC"

_BASE_PALETTE = [
    "#ef4444",
    "#f59e0b",
    "#10b981",
    "#3b82f6",
    "#8b5cf6",
    "#ec4899",
    "#14b8a6",
    "#f97316",
    "#6366f1",
    "#84cc16",
]


def _build_color_palette(count: int) -> list[str]:
    """Generate distinct colors for any number of categories."""
    if count <= len(_BASE_PALETTE):
        return _BASE_PALETTE[:count]
    colors = list(_BASE_PALETTE)
    for idx in range(len(_BASE_PALETTE), count):
        hue = (idx * 137) % 360
        colors.append(f"hsl({hue}, 70%, 55%)")
    return colors


def _safe_json_for_html(data: object) -> str:
    """Serialize JSON safely for embedding inside an HTML ``<script type="application/json">`` tag.

    Escapes ``<``, ``>``, and ``&`` so malicious category names such as
    ``</script><script>alert(1)</script>`` can never break out of the script element.
    """
    serialized = json.dumps(data, ensure_ascii=False)
    return (
        serialized.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def generate_html_report(
    service: FinanceService,
    output_path: Path | str,
    *,
    transactions: list[Transaction] | None = None,
    language: str = "en",
) -> Path:
    """Render an HTML5 Chart.js financial health report safely to disk."""
    target = Path(output_path)
    tr = Translator(language)
    scoped = service.transactions if transactions is None else transactions
    kpis = service.calculate_kpis(scoped)
    health_title, _, health_desc = tr.health_label(kpis.health_status)

    expenses_by_cat: dict[str, Decimal] = {}
    for tx in scoped:
        if tx.transaction_type is TransactionType.EXPENSE:
            expenses_by_cat[tx.category] = expenses_by_cat.get(tx.category, Decimal("0.00")) + tx.amount

    sorted_cats = sorted(expenses_by_cat.items(), key=lambda item: item[1], reverse=True)
    cat_labels = [cat for cat, _ in sorted_cats]
    cat_values = [float(val) for _, val in sorted_cats]

    evolution = service.monthly_evolution(scoped)
    months = [m for m, _, _ in evolution]
    monthly_income = [float(inc) for _, inc, _ in evolution]
    monthly_expenses = [float(exp) for _, _, exp in evolution]

    chart_payload = {
        "categoryLabels": cat_labels,
        "categoryValues": cat_values,
        "categoryColors": _build_color_palette(len(cat_labels)),
        "months": months,
        "monthlyIncome": monthly_income,
        "monthlyExpenses": monthly_expenses,
        "incomeSeriesLabel": tr.t("html_income_series"),
        "expenseSeriesLabel": tr.t("html_expense_series"),
    }

    lang_attr = "pt-BR" if tr.language == "pt" else "en"
    balance_color = "var(--accent-green)" if kpis.net_balance >= Decimal("0.00") else "var(--accent-red)"

    html_content = f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(tr.t("html_page_title"))}</title>
    <script src="{CHART_JS_URL}" integrity="{CHART_JS_SRI}" crossorigin="anonymous"></script>
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --text-color: #f8fafc;
            --muted-text: #94a3b8;
            --accent-green: #22c55e;
            --accent-red: #ef4444;
            --accent-blue: #3b82f6;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            margin: 0;
            padding: 24px;
        }}
        .dashboard-shell {{
            max-width: 1240px;
            margin: 0 auto;
        }}
        .header {{
            text-align: center;
            padding: 8px 0 22px;
        }}
        .header h1 {{ margin: 0 0 6px; }}
        .header p {{ color: var(--muted-text); margin: 6px 0; }}
        .status-badge {{
            display: inline-block;
            margin-top: 8px;
            padding: 6px 14px;
            border-radius: 999px;
            background: var(--card-bg);
            border: 1px solid #334155;
            font-size: 0.9rem;
        }}
        .kpi-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 20px;
            margin-bottom: 24px;
        }}
        .kpi-card {{
            background: var(--card-bg);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
            text-align: center;
        }}
        .kpi-title {{ font-size: 0.85rem; color: var(--muted-text); text-transform: uppercase; letter-spacing: 0.04em; }}
        .kpi-value {{ font-size: 1.75rem; font-weight: 700; margin: 10px 0 0; }}
        .charts-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
            gap: 24px;
        }}
        .chart-card {{
            background: var(--card-bg);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
        }}
        .chart-card h3 {{ text-align: center; color: #cbd5e1; margin: 0 0 16px; }}
        .chart-wrap {{
            position: relative;
            height: 360px;
            width: 100%;
        }}
        footer {{ text-align: center; color: var(--muted-text); margin-top: 22px; font-size: 0.8rem; }}
    </style>
</head>
<body>
    <div class="dashboard-shell">
    <div class="header">
        <h1>{html.escape(tr.t("html_page_title"))}</h1>
        <p>{html.escape(tr.t("html_header_subtitle"))}</p>
        <div class="status-badge"><strong>{html.escape(health_title)}</strong> — {html.escape(health_desc)}</div>
    </div>

    <div class="kpi-container">
        <div class="kpi-card">
            <div class="kpi-title">{html.escape(tr.t("kpi_income"))}</div>
            <div class="kpi-value" style="color: var(--accent-green);">{html.escape(tr.money(kpis.total_income))}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">{html.escape(tr.t("kpi_expenses"))}</div>
            <div class="kpi-value" style="color: var(--accent-red);">{html.escape(tr.money(kpis.total_expenses))}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">{html.escape(tr.t("kpi_balance"))}</div>
            <div class="kpi-value" style="color: {balance_color};">{html.escape(tr.money(kpis.net_balance))}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">{html.escape(tr.t("kpi_savings_rate"))}</div>
            <div class="kpi-value" style="color: var(--accent-blue);">{kpis.savings_rate:.1f}%</div>
        </div>
    </div>

    <div class="charts-container">
        <div class="chart-card">
            <h3>{html.escape(tr.t("html_chart_cat"))}</h3>
            <div class="chart-wrap">
                <canvas id="chartCategories"></canvas>
            </div>
        </div>
        <div class="chart-card">
            <h3>{html.escape(tr.t("html_chart_monthly"))}</h3>
            <div class="chart-wrap">
                <canvas id="chartEvolution"></canvas>
            </div>
        </div>
    </div>

    <footer>{html.escape(tr.t("html_footer"))}</footer>
    </div>

    <script id="dashboard-data" type="application/json">{_safe_json_for_html(chart_payload)}</script>
    <script>
        const payload = JSON.parse(document.getElementById('dashboard-data').textContent);

        const ctxCat = document.getElementById('chartCategories').getContext('2d');
        new Chart(ctxCat, {{
            type: 'doughnut',
            data: {{
                labels: payload.categoryLabels,
                datasets: [{{
                    data: payload.categoryValues,
                    backgroundColor: payload.categoryColors,
                    borderColor: '#1e293b',
                    borderWidth: 2
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ position: 'bottom', labels: {{ color: '#f8fafc', padding: 14 }} }} }}
            }}
        }});

        const ctxEv = document.getElementById('chartEvolution').getContext('2d');
        new Chart(ctxEv, {{
            type: 'bar',
            data: {{
                labels: payload.months,
                datasets: [
                    {{ label: payload.incomeSeriesLabel, data: payload.monthlyIncome, backgroundColor: '#22c55e', borderRadius: 6 }},
                    {{ label: payload.expenseSeriesLabel, data: payload.monthlyExpenses, backgroundColor: '#ef4444', borderRadius: 6 }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{
                    x: {{ ticks: {{ color: '#f8fafc' }}, grid: {{ color: 'rgba(148, 163, 184, 0.12)' }} }},
                    y: {{ ticks: {{ color: '#f8fafc' }}, grid: {{ color: 'rgba(148, 163, 184, 0.12)' }} }}
                }},
                plugins: {{ legend: {{ labels: {{ color: '#f8fafc' }} }} }}
            }}
        }});
    </script>
</body>
</html>
"""

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html_content, encoding="utf-8")
        logger.info("Generated HTML5 report at '%s'.", target)
        return target
    except OSError as exc:
        raise DataSaveError(f"Failed to write HTML report to '{target}': {exc}") from exc
