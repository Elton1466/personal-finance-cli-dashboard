<div align="center">

# Personal Finance CLI & Dashboard

**Modular Python 3.10+ personal finance tracker with dual-mode dashboards (Rich Terminal + HTML5 Chart.js), budget limits, savings goals, and signed CSV/Excel I/O.**

[🇺🇸 English](#-english) · [🇧🇷 Português](#-português)

[![CI](https://img.shields.io/github/actions/workflow/status/Elton1466/personal-finance-cli-dashboard/ci.yml?style=flat-square&label=CI)](https://github.com/Elton1466/personal-finance-cli-dashboard/actions)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=flat-square&logo=docker&logoColor=white)](#running-with-docker)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)

</div>

---

## 🇺🇸 English

### Problem & Solution

- **Problem:** Tracking personal cash flow in ad-hoc spreadsheets often lacks automated KPI diagnostics, category budget monitoring, and reproducible signed CSV imports.
- **Solution:** A modular Python CLI application that centralizes income/expense ledgers in JSON, validates inputs defensively, computes financial health indicators (savings rate, income commitment, net balance), and outputs both a Rich terminal dashboard and a standalone HTML5 Chart.js dark-mode report.

### Key Features

- **Dual-Mode Financial Health Dashboard:** Interactive terminal views (`Rich` panels, ASCII bars, budget progress bars, date/category filters) plus standalone HTML5 Chart.js report export (category donut chart + monthly income vs. expense bar chart).
- **Automated Health Diagnostics:** Classifies financial posture based on income commitment ratio and net balance.
- **Signed CSV / Excel I/O (`+` / `-`):** Exports and imports semicolon-delimited CSV files with automatic Credit (`+`) vs. Debit (`-`) detection.
- **Headless CLI Automation:** Supports non-interactive flags (`--import-csv`, `--export-html`, `--summary`) for Dockerized execution and automated reporting pipelines.
- **Unit-Tested Core Logic:** Automated `unittest` / `pytest` suite covering ledger balance math, JSON persistence, CSV round-trips, KPI scoring, HTML generation, and input validators.

### System Architecture

```mermaid
flowchart LR
    Input[Interactive CLI / CSV Import] --> Main[src/main.py]
    Main --> Manager[FinanceManager & Models]
    Manager --> Store[(JSON Ledger / Signed CSV)]
    Manager --> Dash[FinancialDashboard KPI Engine]
    Dash --> RichUI[Rich Terminal Views]
    Dash --> HtmlOut[Standalone HTML5 Chart.js Report]
```

### Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Language** | Python 3.10+ (`dataclasses`, `typing`, `argparse`, `csv`, `json`) |
| **CLI & Reporting** | `rich`, `colorama`, Chart.js (generated HTML5 report) |
| **Testing & Quality** | `unittest`, `pytest`, `pytest-cov`, `ruff` |
| **DevOps & Automation** | Docker, GNU Make, GitHub Actions CI |

### Project Structure

```text
personal-finance-cli-dashboard/
├── .github/workflows/ci.yml      # Ruff lint, unittest/pytest coverage, headless smoke test & Docker build
├── data/
│   └── sample_transactions.csv   # Anonymized signed CSV dataset for immediate testing
├── src/
│   ├── main.py                   # Interactive menu & headless CLI entrypoint
│   ├── dashboard.py              # Financial health KPI engine (Rich CLI + HTML5 Chart.js)
│   ├── finance_manager.py        # Ledger operations, budgets, goals, JSON & CSV/Excel I/O
│   ├── models.py                 # Domain dataclasses (Transaction, Budget, Goal)
│   └── utils.py                  # Input validators, masking & formatting helpers
├── tests/
│   ├── test_dashboard.py         # KPI math, health status & HTML export tests
│   ├── test_finance.py           # Ledger, JSON persistence & signed CSV import/export tests
│   └── test_utils.py             # Validator edge cases & headless CLI integration test
├── .env.example
├── Dockerfile
├── Makefile
├── pyproject.toml
├── requirements.txt
├── LICENSE
└── README.md
```

### Getting Started

#### Prerequisites
- Python `3.10+`
- `Docker` *(optional)*

#### 1. Clone & Install Dependencies
```bash
git clone https://github.com/Elton1466/personal-finance-cli-dashboard.git
cd personal-finance-cli-dashboard
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

#### 2. Run Interactive CLI
```bash
make run
# or: python3 src/main.py
```

#### 3. Generate a Headless Report from Sample Data
```bash
make report
# or: python3 src/main.py --import-csv data/sample_transactions.csv --export-html dashboard.html --summary
```

#### 4. Running with Docker
```bash
docker build -t personal-finance-cli .

# Headless report using bundled sample dataset
docker run --rm -v "$(pwd):/out" personal-finance-cli \
  --import-csv data/sample_transactions.csv \
  --export-html /out/dashboard.html \
  --summary

# Interactive terminal mode
docker run -it --rm personal-finance-cli
```

#### 5. Run Tests
```bash
make test
# or: python3 -m unittest discover -s tests -v
```

### AI Assistance Note

AI coding tools were used as a development assistant during refactoring, documentation, test scaffolding, and CI/CD setup. All architectural decisions, code reviews, and validations were conducted and verified by the author.

### License & Contact

Licensed under the [MIT License](LICENSE).  
**Author:** Elton Lima Araujo · [LinkedIn](https://www.linkedin.com/in/elton-lima-araujo/) · [Email](mailto:eltonlimaaraujo@outlook.com) · [Portfolio](https://portfolio-elton-araujo.vercel.app/)

---

## 🇧🇷 Português

### Problema & Solução

- **Problema:** O acompanhamento financeiro em planilhas avulsas frequentemente carece de diagnósticos automatizados de KPIs, controle de teto por categoria e importação padronizada de extratos CSV.
- **Solução:** Aplicação modular em Python 3.10+ que centraliza receitas, despesas, orçamentos e metas em JSON, valida entradas de forma defensiva e gera dashboards duplos: interface interativa no terminal (Rich) e relatório web HTML5 com Chart.js.

### Principais Funcionalidades

- **Dashboard Duplo de Saúde Financeira:** Visualização interativa no terminal (`Rich`, barras proporcionais, progresso de orçamentos e filtros por data/categoria) + exportação de relatório HTML5 independente com gráficos Chart.js.
- **Diagnóstico Automático:** Classificação da saúde financeira a partir da taxa de comprometimento da renda e do saldo líquido.
- **Importação e Exportação CSV / Excel com Sinal (`+` / `-`):** Reconhecimento automático de Créditos (`+`) e Débitos (`-`) em arquivos separados por ponto e vírgula.
- **Modo Headless via CLI:** Flags não interativas (`--import-csv`, `--export-html`, `--summary`) para automação em pipelines e containers Docker.
- **Testes Automatizados:** Suíte em `unittest`/`pytest` cobrindo cálculos de saldo, persistência JSON, importação/exportação CSV, KPIs, geração de HTML e validações.

### Como Executar Localmente

```bash
git clone https://github.com/Elton1466/personal-finance-cli-dashboard.git
cd personal-finance-cli-dashboard
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Menu interativo no terminal
make run

# Relatório rápido usando o dataset de exemplo
make report

# Executar suíte de testes
make test
```

### Executar com Docker

```bash
docker build -t personal-finance-cli .
docker run --rm -v "$(pwd):/out" personal-finance-cli \
  --import-csv data/sample_transactions.csv \
  --export-html /out/dashboard.html \
  --summary
```

### Nota sobre Uso de IA

Ferramentas de IA foram utilizadas como apoio no processo de refatoração, documentação, criação de testes e configuração de CI/CD. Todas as decisões arquiteturais, revisões de código e validações foram conduzidas e verificadas pelo autor.

### Licença & Contato

Distribuído sob a licença [MIT](LICENSE).  
**Autor:** Elton Lima Araujo · [LinkedIn](https://www.linkedin.com/in/elton-lima-araujo/) · [E-mail](mailto:eltonlimaaraujo@outlook.com) · [Portfólio](https://portfolio-elton-araujo.vercel.app/)

---

<div align="center">

[↑ Back to Top / Voltar ao topo](#personal-finance-cli--dashboard)

</div>
