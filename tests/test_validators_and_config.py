"""Unit tests for Decimal validators, currency formatting, date parsing, and AppConfig."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from personal_finance.config import AppConfig, configure_logging, load_dotenv
from personal_finance.exceptions import ValidationError
from personal_finance.validators import (
    format_currency,
    parse_date,
    parse_decimal_amount,
    validate_date_range,
)


class TestParseDecimalAmount:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("1000", Decimal("1000.00")),
            ("1234.56", Decimal("1234.56")),
            ("1,234.56", Decimal("1234.56")),
            ("1,234,567.89", Decimal("1234567.89")),
            ("1.234,56", Decimal("1234.56")),
            ("1.234.567,89", Decimal("1234567.89")),
            ("R$ 1.250,50", Decimal("1250.50")),
            ("$ 2,500.75", Decimal("2500.75")),
            (150, Decimal("150.00")),
            (99.95, Decimal("99.95")),
            (Decimal("42.10"), Decimal("42.10")),
        ],
    )
    def test_accepts_international_and_brazilian_formats(
        self, raw: str | int | float | Decimal, expected: Decimal
    ) -> None:
        assert parse_decimal_amount(raw) == expected

    def test_handles_negative_and_zero_controls(self) -> None:
        assert parse_decimal_amount("-250,50", allow_negative=True) == Decimal("-250.50")
        assert parse_decimal_amount("0", allow_zero=True) == Decimal("0.00")

        with pytest.raises(ValidationError):
            parse_decimal_amount("-10.00", allow_negative=False)
        with pytest.raises(ValidationError):
            parse_decimal_amount("0.00", allow_zero=False)

    @pytest.mark.parametrize("bad_input", ["", "abc", "-", "12.34.56", "1,23,45", float("nan"), float("inf")])
    def test_rejects_malformed_or_non_finite_amounts(self, bad_input: object) -> None:
        with pytest.raises(ValidationError):
            parse_decimal_amount(bad_input)  # type: ignore[arg-type]

    def test_enforces_min_and_max_bounds(self) -> None:
        with pytest.raises(ValidationError):
            parse_decimal_amount("5.00", min_value=Decimal("10.00"))
        with pytest.raises(ValidationError):
            parse_decimal_amount("500.00", max_value=Decimal("100.00"))


class TestFormatCurrency:
    def test_no_rounding_bug_on_near_integer_cents(self) -> None:
        # Regression test: legacy implementation returned "R$ 2,99" for 1.99.
        assert format_currency(Decimal("1.99"), symbol="R$", thousands_sep=".", decimal_sep=",") == "R$ 1,99"
        assert format_currency(Decimal("1234.56"), symbol="$", thousands_sep=",", decimal_sep=".") == "$ 1,234.56"
        assert format_currency(Decimal("-1234.56"), symbol="R$", thousands_sep=".", decimal_sep=",") == "-R$ 1.234,56"


class TestDateParsing:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("2026-09-15", date(2026, 9, 15)),
            ("15-09-2026", date(2026, 9, 15)),
            ("15/09/2026", date(2026, 9, 15)),
        ],
    )
    def test_parses_iso_and_brazilian_dates(self, raw: str, expected: date) -> None:
        assert parse_date(raw) == expected

    def test_rejects_invalid_and_future_dates(self) -> None:
        with pytest.raises(ValidationError):
            parse_date("2026/99/99")
        with pytest.raises(ValidationError):
            parse_date("")
        with pytest.raises(ValidationError):
            parse_date("2026-12-31", allow_future=False, reference_date=date(2026, 12, 1))

    def test_validate_date_range(self) -> None:
        validate_date_range(date(2026, 1, 1), date(2026, 1, 31))
        validate_date_range(date(2026, 1, 1), None)
        with pytest.raises(ValidationError):
            validate_date_range(date(2026, 2, 1), date(2026, 1, 1))


class TestConfigAndLogging:
    def test_loads_dotenv_and_respects_overrides(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("FINANCE_DATA_FILE", raising=False)
        monkeypatch.delenv("FINANCE_EXPORT_DIR", raising=False)
        monkeypatch.delenv("FINANCE_LANG", raising=False)
        monkeypatch.delenv("FINANCE_LOG_LEVEL", raising=False)

        env_file = tmp_path / ".env"
        env_file.write_text(
            "# Sample comment\n"
            "FINANCE_DATA_FILE=custom_ledger.json\n"
            'FINANCE_EXPORT_DIR="exports"\n'
            "FINANCE_LANG=pt-BR\n"
            "FINANCE_LOG_LEVEL=INFO\n",
            encoding="utf-8",
        )

        loaded = load_dotenv(env_file)
        assert loaded["FINANCE_DATA_FILE"] == "custom_ledger.json"
        assert loaded["FINANCE_EXPORT_DIR"] == "exports"

        cfg = AppConfig.from_env(dotenv_path=env_file)
        assert cfg.data_file == Path("custom_ledger.json")
        assert cfg.export_dir == Path("exports")
        assert cfg.language == "pt"
        assert cfg.log_level == "INFO"

        overridden = AppConfig.from_env(
            dotenv_path=env_file,
            data_file_override="cli.json",
            language_override="en",
        )
        assert overridden.data_file == Path("cli.json")
        assert overridden.language == "en"

        logger = configure_logging("DEBUG")
        assert logger.name == "personal_finance"
