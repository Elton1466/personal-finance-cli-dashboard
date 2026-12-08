"""Monetary and date parsing/formatting utilities with exact Decimal precision."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from personal_finance.exceptions import ValidationError

CENT = Decimal("0.01")
_CURRENCY_STRIP_RE = re.compile(r"(?i)(r\$|us\$|€|£|¥|\$|\s)")
_BR_THOUSANDS_RE = re.compile(r"^[+-]?\d{1,3}(\.\d{3})+(,\d+)?$")
_US_THOUSANDS_RE = re.compile(r"^[+-]?\d{1,3}(,\d{3})+(\.\d+)?$")
_PLAIN_DECIMAL_RE = re.compile(r"^[+-]?\d+([.,]\d+)?$")


def quantize_money(value: Decimal) -> Decimal:
    """Round a Decimal to 2 decimal places using standard half-up rounding."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def parse_decimal_amount(
    raw: str | int | float | Decimal,
    *,
    allow_negative: bool = False,
    allow_zero: bool = False,
    min_value: Decimal | None = None,
    max_value: Decimal | None = None,
) -> Decimal:
    """Parse monetary inputs in international (1,234.56) or Brazilian (1.234,56) formats.

    Returns an exact ``Decimal`` quantized to 2 decimal places or raises ``ValidationError``.
    """
    if isinstance(raw, Decimal):
        value = raw
    elif isinstance(raw, int) and not isinstance(raw, bool):
        value = Decimal(raw)
    elif isinstance(raw, float):
        value = Decimal(str(raw))
    elif isinstance(raw, str):
        cleaned = _CURRENCY_STRIP_RE.sub("", raw.strip())
        if not cleaned or cleaned in {"+", "-", ".", ","}:
            raise ValidationError(f"Invalid monetary amount: {raw!r}")

        normalized = _normalize_number_string(cleaned, original=raw)
        try:
            value = Decimal(normalized)
        except InvalidOperation as exc:
            raise ValidationError(f"Invalid monetary amount: {raw!r}") from exc
    else:
        raise ValidationError(f"Unsupported amount type: {type(raw).__name__}")

    if not value.is_finite():
        raise ValidationError(f"Amount must be finite: {raw!r}")

    value = quantize_money(value)

    if not allow_negative and value < Decimal("0.00"):
        raise ValidationError("Negative amounts are not allowed.")
    if not allow_zero and value == Decimal("0.00"):
        raise ValidationError("Amount must be greater than zero.")
    if min_value is not None and value < min_value:
        raise ValidationError(f"Amount cannot be less than {min_value:.2f}.")
    if max_value is not None and value > max_value:
        raise ValidationError(f"Amount cannot be greater than {max_value:.2f}.")

    return value


def _normalize_number_string(cleaned: str, *, original: str) -> str:
    """Convert BR or US formatted number strings into canonical Decimal syntax."""
    if _BR_THOUSANDS_RE.match(cleaned):
        return cleaned.replace(".", "").replace(",", ".")
    if _US_THOUSANDS_RE.match(cleaned):
        return cleaned.replace(",", "")
    if _PLAIN_DECIMAL_RE.match(cleaned):
        return cleaned.replace(",", ".")

    # Mixed separators where thousands grouping wasn't strictly 3 digits (reject ambiguous input)
    raise ValidationError(
        f"Invalid numeric format: {original!r}. Examples: '1234.56', '1,234.56', or '1.234,56'."
    )


def format_currency(
    value: Decimal | int | float,
    *,
    symbol: str = "$",
    thousands_sep: str = ",",
    decimal_sep: str = ".",
) -> str:
    """Format a monetary amount accurately without floating-point rounding drift."""
    dec = quantize_money(value if isinstance(value, Decimal) else Decimal(str(value)))
    sign = "-" if dec < Decimal("0.00") else ""
    abs_dec = abs(dec)

    # Format with canonical comma thousands and dot decimal, then translate separators.
    formatted = f"{abs_dec:,.2f}"
    int_part, frac_part = formatted.split(".")
    if thousands_sep != ",":
        int_part = int_part.replace(",", thousands_sep)

    return f"{sign}{symbol} {int_part}{decimal_sep}{frac_part}"


def parse_date(
    raw: str,
    *,
    allow_future: bool = True,
    reference_date: date | None = None,
) -> date:
    """Parse a date string accepting ISO (YYYY-MM-DD) and BR (DD-MM-YYYY, DD/MM/YYYY)."""
    text = raw.strip()
    if not text:
        raise ValidationError("Date cannot be empty.")

    parsed: date | None = None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            parsed = datetime.strptime(text, fmt).date()
            break
        except ValueError:
            continue

    if parsed is None:
        raise ValidationError(
            f"Invalid date format: {raw!r}. Use YYYY-MM-DD or DD-MM-YYYY."
        )

    today = reference_date or date.today()
    if not allow_future and parsed > today:
        raise ValidationError("Date cannot be in the future.")

    return parsed


def validate_date_range(start_date: date | None, end_date: date | None) -> None:
    """Validate that start_date is not after end_date when both bounds are provided."""
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValidationError("Start date cannot be after end date.")
