"""Rich CLI package for interactive and headless workflows."""

from personal_finance.cli.app import FinanceCLI, main, parse_args, run_headless

__all__ = ["FinanceCLI", "main", "parse_args", "run_headless"]
