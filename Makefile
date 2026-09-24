# ==============================================================================
# Makefile - controle-financeiro-python
# Automação de execução, testes e limpeza
# ==============================================================================

PYTHON = python3

all: test

run:
	$(PYTHON) src/main.py

test:
	$(PYTHON) -m unittest discover -s tests

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -f *.bak *.tmp

.PHONY: all run test clean
