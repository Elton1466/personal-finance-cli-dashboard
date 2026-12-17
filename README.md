<div align="center">

# Personal Finance CLI & Dashboard

**Modular Python 3.10+ personal finance tracker with exact `Decimal` ledger arithmetic, atomic JSON persistence, signed CSV I/O, bilingual (`EN` / `PT-BR`) Rich terminal UI, and Chart.js HTML5 reporting.**

[![CI](https://img.shields.io/github/actions/workflow/status/Elton1466/personal-finance-cli-dashboard/ci.yml?style=flat-square&label=CI)](https://github.com/Elton1466/personal-finance-cli-dashboard/actions)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Non--Root-2496ED?style=flat-square&logo=docker&logoColor=white)](#docker)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)

> [🇧🇷 Leia a documentação em Português (PT-BR)](README.pt-BR.md)

</div>

---

## 1. Project Overview

`personal-finance-cli-dashboard` is a layered Python CLI application for tracking personal cash flow, monthly category budgets, and savings goals. It separates domain logic, persistence, visual reporting, and terminal presentation into an installable package (`pfinance`) that runs both interactively (`Rich` UI with `EN` and `PT-BR` language support) and headlessly for scripted or containerized reporting workflows.

## 2. Problem Statement

Tracking personal finances in ad-hoc spreadsheets frequently leads to inconsistent categorization, floating-point rounding drift, brittle statement imports, and manual KPI calculations. This project addresses those gaps with an exact `Decimal` ledger, atomic JSON storage, strict CSV statement validation with per-row error reporting, and reproducible terminal and HTML5 dashboards.

## 3. Key Features

- **Exact Monetary Precision (`Decimal`):** All transaction amounts, budgets, goals, and KPIs use `decimal.Decimal` quantized to 2 decimal places (`ROUND_HALF_UP`), avoiding binary `float` drift.
- **Ledger CRUD with Unique IDs:** Create, list, filter (case-insensitive category, single-sided or bounded date ranges, month, type), edit, and remove transactions by short UUID (or unique prefix).
- **Atomic JSON Persistence (v2.1):** Writes ledger updates through temporary files + `os.fsync` + `os.replace`, raises explicit errors on corrupted JSON instead of silently overwriting data, and remains backward-compatible with v2.0 JSON ledgers.
- **Monthly-Scoped Budgets & Savings Goals:** Evaluates category spending limits per month (case-insensitively) and tracks savings goal contributions, progress percentages, and deadlines directly from the CLI.
- **Strict Signed CSV I/O (Excel-Compatible):** Imports UTF-8/UTF-8-BOM semicolon, comma, or tab CSVs with `+`/`-` sign and EN/PT keyword detection, supports both US (`1,234.56`) and Brazilian (`1.234,56`) numeric formats, reports rejected rows without silently mutating dates, and neutralizes spreadsheet formula prefixes (`=`, `+`, `-`, `@`) on export.
- **Dual-Mode Dashboard & Bilingual UI (`EN` / `PT-BR`):** Interactive `Rich` terminal dashboard plus dark-mode HTML5 `Chart.js` v4.4.7 report (pinned with SHA-384 Subresource Integrity and XSS-safe `<script type="application/json">` data embedding). Switch language via `--lang en|pt`, `FINANCE_LANG`, or the interactive menu.
- **Headless Automation Mode:** Non-interactive flags (`--import-csv`, `--export-html`, `--export-csv`, `--summary`, `--month YYYY-MM`, `--data-file`, `--lang`) with proper exit codes and structured logging.

### Terminal & HTML5 Dashboard Screenshots

<p align="center">
  <img src="docs/images/html-dashboard.png" alt="Personal Finance CLI — Generated HTML5 Chart.js Dashboard" width="960" />
</p>

<p align="center">
  <img src="docs/images/terminal-dashboard.svg" alt="Personal Finance CLI — Terminal Financial Health Dashboard" width="960" />
</p>

<details>
<summary>View more terminal captures (Interactive Menu &amp; Ledger / Savings Goals)</summary>

<p align="center">
  <img src="docs/images/terminal-menu.svg" alt="Personal Finance CLI — Interactive Menu" width="840" />
</p>

<p align="center">
  <img src="docs/images/terminal-transactions-goals.svg" alt="Personal Finance CLI — Ledger Transactions and Savings Goals" width="960" />
</p>

</details>

## 4. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Language & Stdlib** | Python 3.10+ (`decimal`, `dataclasses`, `enum`, `argparse`, `csv`, `json`, `logging`, `tempfile`) |
| **Terminal UI & Reporting** | `rich`, HTML5 + Chart.js `4.4.7` (loaded via jsDelivr CDN with SHA-384 SRI) |
| **Quality & Testing** | `pytest`, `pytest-cov`, `ruff` (`E,F,W,I,B,UP,S`), `mypy` |
| **Packaging & Automation** | `pyproject.toml` (`setuptools`), Docker (non-root `python:3.12-slim`), GNU Make, GitHub Actions CI |

## 5. Architecture

```mermaid
flowchart LR
    CLI["cli/app.py & cli/views.py (Rich UI + argparse + i18n)"] --> SVC["services/finance_service.py (Pure Domain Logic)"]
    CLI --> RPT["reporting/html_report.py (Safe Chart.js HTML5)"]
    RPT --> SVC
    SVC --> DOM["models.py & validators.py (Decimal + UUID)"]
    SVC --> JSON["storage/json_repository.py (Atomic JSON v2.1)"]
    SVC --> CSV["storage/csv_io.py (Validated Signed CSV)"]
    CLI --> CFG["config.py (.env + logging)"]
```

Business logic in `FinanceService` has zero `print()` or terminal UI dependencies, making core financial rules independently testable and reusable across CLI, headless scripts, or future interfaces.

## 6. Project Structure

```text
personal-finance-cli-dashboard/
├── .github/workflows/ci.yml              # Ruff, Mypy, Pytest coverage gate, headless & Docker smoke checks
├── data/
│   └── sample_transactions.csv           # Anonymized signed CSV dataset (8 transactions)
├── docs/
│   └── images/                           # Rich terminal SVG captures for EN & PT-BR docs
├── src/personal_finance/
│   ├── __init__.py                       # Package metadata & version
│   ├── __main__.py                       # `python -m personal_finance` entrypoint
│   ├── config.py                         # .env loader, AppConfig & logging setup
│   ├── exceptions.py                     # Domain & persistence exception hierarchy
│   ├── models.py                         # Decimal dataclasses (Transaction, Budget, Goal, KPIs, Reports)
│   ├── validators.py                     # BR/US Decimal parser, currency formatter & date validators
│   ├── storage/
│   │   ├── json_repository.py            # Atomic JSON ledger repository (v2.1 + v2.0 read support)
│   │   └── csv_io.py                     # Strict signed CSV importer & formula-safe exporter
│   ├── services/
│   │   └── finance_service.py            # Pure domain service (CRUD, filters, budgets, goals, KPIs)
│   ├── reporting/
│   │   └── html_report.py                # XSS-safe HTML5 Chart.js v4.4.7 report generator
│   └── cli/
│       ├── i18n.py                       # EN / PT-BR translation catalog & locale currency formatter
│       ├── views.py                      # Rich terminal tables, charts & report renderers
│       └── app.py                        # Interactive CLI controller & headless argparse runner
├── tests/
│   ├── test_validators_and_config.py     # Decimal/date parsing, formatting & .env config tests
│   ├── test_models_and_storage.py        # Domain validation, atomic JSON, legacy v2.0 & CSV tests
│   ├── test_finance_service.py           # Exact math, monthly budgets, goals, filters & KPI tests
│   └── test_reporting_and_cli.py         # XSS/SRI HTML tests, Rich view tests & headless CLI tests
├── .dockerignore
├── .env.example
├── Dockerfile
├── Makefile
├── pyproject.toml
├── requirements.txt
├── LICENSE
├── README.md
└── README.pt-BR.md
```

## 7. Installation

### Prerequisites
- Python `3.10+`
- Docker *(optional)*

### Local Setup
```bash
git clone https://github.com/Elton1466/personal-finance-cli-dashboard.git
cd personal-finance-cli-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

## 8. Usage

### Interactive CLI (`EN` or `PT-BR`)
```bash
pfinance
# or start directly in Portuguese:
pfinance --lang pt
# or via module / Makefile:
make run
```

### Headless Reporting Pipeline
```bash
pfinance \
  --import-csv data/sample_transactions.csv \
  --export-html dashboard.html \
  --month 2026-09 \
  --summary
```

### Configuration via `.env` or Environment Variables
| Variable | Default | Description |
| :--- | :--- | :--- |
| `FINANCE_DATA_FILE` | `financas.json` | Path to the local JSON ledger file |
| `FINANCE_EXPORT_DIR` | `.` | Base directory for relative HTML/CSV exports |
| `FINANCE_LANG` | `en` | Default CLI & report language (`en` or `pt`) |
| `FINANCE_LOG_LEVEL` | `WARNING` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`) |

### Docker
```bash
docker build -t personal-finance-cli .

# Generate a headless HTML5 report using the bundled sample dataset
docker run --rm -v "$(pwd):/app/out" personal-finance-cli \
  --import-csv data/sample_transactions.csv \
  --export-html /app/out/dashboard.html \
  --summary

# Launch interactive terminal session
docker run -it --rm personal-finance-cli
```

## 9. Examples

Running the bundled dataset (`data/sample_transactions.csv`) in headless mode outputs:

```text
Imported 8 transactions from 'data/sample_transactions.csv' (0 rows rejected).
HTML5 dashboard report generated at 'dashboard.html'.
Transactions: 8 | Income: 7900.00 | Expenses: 4600.50 | Net Balance: 3299.50 | Savings Rate: 41.8% | Status: GOOD
```

Running the same dataset in Portuguese (`--lang pt`):

```text
8 transações importadas de 'data/sample_transactions.csv' (0 linhas rejeitadas).
Relatório HTML5 gerado em 'dashboard.html'.
Transactions: 8 | Income: 7900.00 | Expenses: 4600.50 | Net Balance: 3299.50 | Savings Rate: 41.8% | Status: BOM
```

## 10. Testing

Run the full quality gate (lint, static type checking, and unit/integration tests with coverage):

```bash
make check
# Equivalent commands:
ruff check src tests
mypy src
pytest --cov=personal_finance --cov-report=term-missing
```

The test suite covers exact `Decimal` arithmetic, Brazilian and international number/date parsing, atomic JSON persistence, backward-compatible v2.0 loading, explicit corruption handling, CSV BOM/thousands/rejected-row/formula-sanitization behavior, monthly-scoped budgets, savings goal contributions, HTML XSS escaping & SRI pinning, Rich view rendering, and headless CLI exit codes.

## 11. Roadmap

- Add optional SQLite storage backend (`SQLiteLedgerRepository`) sharing the repository interface for SQL-backed analytics and ACID transactions.
- Add deterministic CSV import deduplication (fingerprint-based idempotency for repeated bank statement imports).
- Add month-over-month (MoM) variance summary in terminal and HTML reports.

## 12. Known Limitations

- **CSV only:** Import/export supports delimited UTF-8/UTF-8-BOM CSV files (binary `.xlsx`/`.xls` workbooks are explicitly rejected with an actionable error).
- **Chart.js CDN requirement:** The generated HTML5 report loads Chart.js `4.4.7` from jsDelivr CDN (pinned with SHA-384 SRI), so rendering the interactive charts requires internet access.
- **Single-user local persistence:** Data is stored in a single local JSON file without multi-user concurrency locking.

## 13. Author & Transparency

**Elton Lima Araujo** — B.S. Information Systems student.  
[LinkedIn](https://www.linkedin.com/in/elton-lima-araujo/) · [Portfolio](https://portfolio-elton-araujo.vercel.app/) · [Email](mailto:eltonlimaaraujo@outlook.com)

*AI Assistance Note: AI coding tools were used as a development assistant during architectural refactoring, documentation, test scaffolding, and CI/CD setup. All engineering decisions, code reviews, and test validations were conducted and verified by the author.*

Licensed under the [MIT License](LICENSE).
