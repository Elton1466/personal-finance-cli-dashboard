<div align="center">

# Personal Finance CLI & Dashboard (PT-BR)

**Aplicação modular em Python 3.10+ para controle financeiro pessoal com aritmética exata em `Decimal`, persistência atômica em JSON, importação/exportação CSV com sinal (`+/-`), interface `Rich` bilíngue (`EN` / `PT-BR`) e relatório HTML5 com Chart.js.**

[![CI](https://img.shields.io/github/actions/workflow/status/Elton1466/personal-finance-cli-dashboard/ci.yml?style=flat-square&label=CI)](https://github.com/Elton1466/personal-finance-cli-dashboard/actions)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)

> [🇺🇸 Read the English documentation](README.md)

</div>

---

## 1. Visão Geral

O `personal-finance-cli-dashboard` é uma aplicação de linha de comando em Python para gestão de fluxo de caixa pessoal, orçamentos mensais por categoria e metas de poupança. O projeto separa domínio financeiro, persistência, geração de relatórios e interface de terminal em um pacote instalável (`pfinance`), com suporte a modo interativo (`Rich` em `EN` e `PT-BR`) e modo *headless* para automação e execução em container Docker.

## 2. Problema & Solução

Controlar finanças pessoais em planilhas avulsas costuma gerar inconsistência de categorias, erros de arredondamento de ponto flutuante, falhas silenciosas ao importar extratos e retrabalho para calcular KPIs. Esta aplicação resolve esses pontos com ledger em `Decimal`, gravação JSON atômica, validação rigorosa de CSV com relatório de linhas rejeitadas e dashboards reproduzíveis no terminal e em HTML5.

## 3. Principais Funcionalidades

- **Precisão Monetária Exata (`Decimal`):** Todas as transações, orçamentos, metas e KPIs utilizam `decimal.Decimal` com 2 casas decimais (`ROUND_HALF_UP`), eliminando desvios binários de `float`.
- **CRUD de Transações por ID Único:** Adição, listagem, filtros combinados ou parciais (categoria case-insensitive, data inicial/final, mês, tipo), edição completa e remoção por UUID curto (ou prefixo único).
- **Persistência JSON Atômica (v2.1):** Gravação via arquivo temporário + `os.fsync` + `os.replace`, levantamento explícito de erro em JSON corrompido (sem sobrescrever dados silenciosamente) e compatibilidade de leitura com arquivos da versão v2.0.
- **Orçamentos Mensais e Metas de Poupança:** Avaliação de limites por categoria escopada ao mês (case-insensitive) e registro de aportes em metas diretamente pelo menu da CLI.
- **Importação e Exportação CSV com Sinal (`+` / `-`):** Suporte a arquivos UTF-8 / UTF-8-BOM delimitados por `;`, `,` ou `\t`, reconhecimento de formatos numéricos brasileiro (`1.234,56`) e internacional (`1,234.56`), datas ISO e BR, relatório de linhas rejeitadas sem alterar datas silenciosamente e neutralização de fórmulas CSV (`=`, `+`, `-`, `@`) na exportação.
- **Dashboard Duplo & Interface Bilíngue (`EN` / `PT-BR`):** Painel interativo no terminal (`Rich`) + relatório HTML5 em tema escuro com `Chart.js 4.4.7` (versão fixada com SHA-384 SRI e serialização segura contra XSS via `<script type="application/json">`). Alternância de idioma por `--lang en|pt`, `FINANCE_LANG` ou menu interativo.
- **Modo Headless para Automação:** Flags `--import-csv`, `--export-html`, `--export-csv`, `--summary`, `--month YYYY-MM`, `--data-file` e `--lang` com códigos de saída padronizados e `logging`.

### Capturas do Dashboard HTML5 & Terminal (Rich UI)

<p align="center">
  <img src="docs/images/html-dashboard-pt.png" alt="Dashboard HTML5 Chart.js gerado pelo Personal Finance CLI (PT-BR)" width="960" />
</p>

<p align="center">
  <img src="docs/images/terminal-dashboard-pt.svg" alt="Painel de Saúde Financeira no Terminal (PT-BR)" width="960" />
</p>

<details>
<summary>Ver mais capturas do terminal (Menu Interativo e Transações / Metas)</summary>

<p align="center">
  <img src="docs/images/terminal-menu.svg" alt="Menu Interativo do Personal Finance CLI" width="840" />
</p>

<p align="center">
  <img src="docs/images/terminal-transactions-goals.svg" alt="Tabela de Transações e Metas de Poupança no Terminal" width="960" />
</p>

</details>

## 4. Stack Tecnológica

| Camada | Tecnologias |
| :--- | :--- |
| **Linguagem & Stdlib** | Python 3.10+ (`decimal`, `dataclasses`, `enum`, `argparse`, `csv`, `json`, `logging`, `tempfile`) |
| **Interface & Relatórios** | `rich`, HTML5 + Chart.js `4.4.7` (via jsDelivr CDN com SHA-384 SRI) |
| **Qualidade & Testes** | `pytest`, `pytest-cov`, `ruff` (`E,F,W,I,B,UP,S`), `mypy` |
| **Empacotamento & CI/CD** | `pyproject.toml` (`setuptools`), Docker (non-root `python:3.12-slim`), GNU Make, GitHub Actions |

## 5. Instalação e Execução

### Pré-requisitos
- Python `3.10+`
- Docker *(opcional)*

### Ambiente Local
```bash
git clone https://github.com/Elton1466/personal-finance-cli-dashboard.git
cd personal-finance-cli-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

### Modo Interativo (em Português ou Inglês)
```bash
pfinance --lang pt
# ou em inglês (padrão):
pfinance
```

### Relatório Headless com Dataset de Exemplo
```bash
pfinance \
  --import-csv data/sample_transactions.csv \
  --export-html dashboard.html \
  --month 2026-09 \
  --lang pt \
  --summary
```

### Docker
```bash
docker build -t personal-finance-cli .

docker run --rm -v "$(pwd):/app/out" personal-finance-cli \
  --import-csv data/sample_transactions.csv \
  --export-html /app/out/dashboard.html \
  --lang pt \
  --summary
```

## 6. Testes e Qualidade Estática

```bash
make check
# ou individualmente:
ruff check src tests
mypy src
pytest --cov=personal_finance --cov-report=term-missing
```

## 7. Limitações Conhecidas

- **Apenas CSV:** A importação/exportação opera exclusivamente sobre arquivos CSV (arquivos binários `.xlsx`/`.xls` são rejeitados explicitamente com mensagem orientativa).
- **CDN do Chart.js:** O relatório HTML5 carrega o Chart.js `4.4.7` via jsDelivr CDN (com verificação SHA-384 SRI), exigindo conexão à internet para renderizar os gráficos no navegador.
- **Persistência local monousuário:** Os dados são armazenados em arquivo JSON local, sem controle de concorrência multiusuário.

## 8. Autor & Transparência

**Elton Lima Araujo** — Graduando em Sistemas de Informação.  
[LinkedIn](https://www.linkedin.com/in/elton-lima-araujo/) · [Portfólio](https://portfolio-elton-araujo.vercel.app/) · [E-mail](mailto:eltonlimaaraujo@outlook.com)

*Nota sobre uso de IA: Ferramentas de IA foram utilizadas como apoio na refatoração arquitetural, documentação, criação de testes e configuração de CI/CD. Todas as decisões de engenharia, revisões de código e validações foram conduzidas e verificadas pelo autor.*

Distribuído sob a licença [MIT](LICENSE).
