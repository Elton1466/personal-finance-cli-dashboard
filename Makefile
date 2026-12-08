# ==============================================================================
# Makefile - personal-finance-cli-dashboard
# Automation for installation, interactive CLI, headless report, tests & QA
# ==============================================================================

PYTHON ?= python3

all: check

install:
	$(PYTHON) -m pip install -e .

install-dev:
	$(PYTHON) -m pip install -e ".[dev]"

run:
	$(PYTHON) -m personal_finance

report:
	$(PYTHON) -m personal_finance --import-csv data/sample_transactions.csv --export-html dashboard.html --summary

test:
	$(PYTHON) -m pytest --cov=personal_finance --cov-report=term-missing

lint:
	$(PYTHON) -m ruff check src tests

typecheck:
	$(PYTHON) -m mypy src

check: lint typecheck test

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache .mypy_cache htmlcov build dist *.egg-info
	rm -f .coverage *.bak *.tmp dashboard.html

.PHONY: all install install-dev run report test lint typecheck check clean
