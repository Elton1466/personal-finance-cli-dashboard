# ==============================================================================
# Makefile - personal-finance-cli-dashboard
# Automation for dependency setup, interactive CLI, headless report, tests & lint
# ==============================================================================

PYTHON = python3

all: test

install:
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) src/main.py

report:
	$(PYTHON) src/main.py --import-csv data/sample_transactions.csv --export-html dashboard.html --summary

test:
	$(PYTHON) -m unittest discover -s tests -v

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -f *.bak *.tmp dashboard.html

.PHONY: all install run report test clean
