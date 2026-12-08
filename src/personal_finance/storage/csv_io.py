"""Strict signed CSV importer and Excel-compatible CSV exporter."""

from __future__ import annotations

import csv
import logging
import re
from decimal import Decimal
from pathlib import Path

from personal_finance.exceptions import CsvImportError, DataSaveError, ValidationError
from personal_finance.models import CsvImportResult, CsvRowError, Transaction, TransactionType
from personal_finance.validators import parse_date, parse_decimal_amount

logger = logging.getLogger(__name__)

_BINARY_SPREADSHEET_EXTENSIONS = {".xlsx", ".xls", ".xlsm", ".ods"}
_DEBIT_KEYWORDS = {
    "debit",
    "expense",
    "outflow",
    "débito",
    "debito",
    "despesa",
    "saída",
    "saida",
}
_CREDIT_KEYWORDS = {
    "credit",
    "income",
    "inflow",
    "crédito",
    "credito",
    "receita",
    "entrada",
}
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_text(value: str) -> str:
    """Neutralize potential CSV spreadsheet formula injection (CWE-1236) in text columns."""
    if value and value[0] in _FORMULA_PREFIXES:
        return f"'{value}"
    return value


def _detect_delimiter(sample: str) -> str:
    first_line = sample.splitlines()[0] if sample.splitlines() else sample
    if ";" in first_line:
        return ";"
    if "," in first_line:
        return ","
    if "\t" in first_line:
        return "\t"
    return ";"


def _looks_like_header(row: list[str]) -> bool:
    if not row:
        return False
    first = row[0].strip().lower()
    return first in {"date", "data", "dt"}


def export_transactions_csv(
    transactions: list[Transaction],
    file_path: Path | str,
) -> Path:
    """Export transactions to a semicolon-delimited UTF-8 CSV file with +/- signed amounts.

    Binary Excel extensions (``.xlsx``, ``.xls``) are rejected to prevent writing
    plain-text CSV data under a misleading spreadsheet extension.
    """
    target = Path(file_path)
    if target.suffix.lower() in _BINARY_SPREADSHEET_EXTENSIONS:
        raise DataSaveError(
            f"Unsupported binary extension '{target.suffix}'. Use a '.csv' filename instead."
        )
    if target.suffix.lower() != ".csv":
        target = target.with_suffix(".csv")

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerow(
                ["Date", "Description", "Category", "Type", "Signed_Amount", "Absolute_Amount"]
            )
            for tx in transactions:
                is_income = tx.transaction_type is TransactionType.INCOME
                signed_str = f"+{tx.amount:.2f}" if is_income else f"-{tx.amount:.2f}"
                type_label = "Credit (+)" if is_income else "Debit (-)"
                writer.writerow(
                    [
                        tx.date.isoformat(),
                        _sanitize_csv_text(tx.description),
                        _sanitize_csv_text(tx.category),
                        type_label,
                        signed_str,
                        f"{tx.amount:.2f}",
                    ]
                )
        logger.info("Exported %d transactions to CSV '%s'.", len(transactions), target)
        return target
    except OSError as exc:
        raise DataSaveError(f"Failed to export CSV to '{target}': {exc}") from exc


def import_transactions_csv(file_path: Path | str) -> CsvImportResult:
    """Parse a signed CSV statement into validated ``Transaction`` objects.

    Supports both English and Portuguese headers/type labels, ISO and Brazilian dates,
    and Brazilian/US thousands/decimal formats. Invalid rows are recorded in
    ``rejected_rows`` instead of silently substituting fallback values.
    """
    source = Path(file_path)
    if not source.exists():
        raise CsvImportError(f"CSV file not found: '{source}'.")
    if source.suffix.lower() in _BINARY_SPREADSHEET_EXTENSIONS:
        raise CsvImportError(
            f"Unsupported binary spreadsheet '{source.suffix}'. Export the file as CSV first."
        )

    transactions: list[Transaction] = []
    rejected_rows: list[CsvRowError] = []

    try:
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            sample = handle.read(4096)
            handle.seek(0)
            delimiter = _detect_delimiter(sample)
            reader = csv.reader(handle, delimiter=delimiter)

            for line_number, row in enumerate(reader, start=1):
                if not row or all(not cell.strip() for cell in row):
                    continue
                if line_number == 1 and _looks_like_header(row):
                    continue

                if len(row) < 4:
                    rejected_rows.append(
                        CsvRowError(
                            line_number=line_number,
                            reason="Expected at least 4 columns (date, description, category, amount/type).",
                            raw_row=row,
                        )
                    )
                    continue

                date_raw = row[0].strip()
                desc_raw = row[1].strip()
                category_raw = row[2].strip() or "General"
                if len(row) >= 5:
                    type_raw = row[3].strip().lower()
                    amount_raw = row[4].strip()
                else:
                    type_raw = ""
                    amount_raw = row[3].strip()

                try:
                    parsed_date = parse_date(date_raw, allow_future=True)
                    parsed_signed = parse_decimal_amount(
                        amount_raw, allow_negative=True, allow_zero=False
                    )
                    tx_type = _resolve_transaction_type(parsed_signed, amount_raw, type_raw)
                    tx = Transaction(
                        description=desc_raw,
                        amount=abs(parsed_signed),
                        transaction_type=tx_type,
                        category=category_raw,
                        date=parsed_date,
                    )
                    transactions.append(tx)
                except ValidationError as exc:
                    rejected_rows.append(
                        CsvRowError(line_number=line_number, reason=str(exc), raw_row=row)
                    )
    except (OSError, UnicodeDecodeError) as exc:
        raise CsvImportError(f"Failed to read CSV file '{source}': {exc}") from exc

    logger.info(
        "Parsed CSV '%s': %d imported, %d rejected.",
        source,
        len(transactions),
        len(rejected_rows),
    )
    return CsvImportResult(
        imported_count=len(transactions),
        rejected_rows=rejected_rows,
        transactions=transactions,
    )


def _resolve_transaction_type(
    parsed_amount: Decimal,
    raw_amount: str,
    raw_type: str,
) -> TransactionType:
    words = set(re.findall(r"[a-zA-ZÀ-ÿ]+", raw_type))
    if parsed_amount < Decimal("0.00") or raw_amount.lstrip().startswith("-"):
        return TransactionType.EXPENSE
    if words & _DEBIT_KEYWORDS:
        return TransactionType.EXPENSE
    if words & _CREDIT_KEYWORDS:
        return TransactionType.INCOME
    return TransactionType.INCOME
