"""Application configuration, lightweight .env loading, and logging setup."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_LANGUAGES = ("en", "pt")
DEFAULT_DATA_FILE = "financas.json"
DEFAULT_EXPORT_DIR = "."
DEFAULT_LANGUAGE = "en"
DEFAULT_LOG_LEVEL = "WARNING"


def load_dotenv(env_path: Path | str = ".env", *, override: bool = False) -> dict[str, str]:
    """Load KEY=VALUE pairs from a local .env file without third-party dependencies.

    Lines starting with '#' and blank lines are ignored. Existing process
    environment variables take precedence unless ``override=True``.
    """
    path = Path(env_path)
    loaded: dict[str, str] = {}
    if not path.is_file():
        return loaded

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        loaded[key] = value
        if override or key not in os.environ:
            os.environ[key] = value

    return loaded


@dataclass(frozen=True)
class AppConfig:
    """Resolved runtime configuration for the application."""

    data_file: Path
    export_dir: Path
    language: str = DEFAULT_LANGUAGE
    log_level: str = DEFAULT_LOG_LEVEL

    @classmethod
    def from_env(
        cls,
        *,
        dotenv_path: Path | str = ".env",
        data_file_override: str | None = None,
        language_override: str | None = None,
    ) -> AppConfig:
        """Build configuration from .env file, environment variables, and CLI overrides."""
        load_dotenv(dotenv_path)

        raw_data_file = (
            data_file_override
            if data_file_override is not None
            else (os.getenv("FINANCE_DATA_FILE") or DEFAULT_DATA_FILE)
        )
        raw_export_dir = os.getenv("FINANCE_EXPORT_DIR") or DEFAULT_EXPORT_DIR
        lang_source = (
            language_override
            if language_override is not None
            else (os.getenv("FINANCE_LANG") or DEFAULT_LANGUAGE)
        )
        raw_lang = lang_source.strip().lower()
        if raw_lang in {"pt-br", "pt_br"}:
            raw_lang = "pt"
        if raw_lang not in SUPPORTED_LANGUAGES:
            raw_lang = DEFAULT_LANGUAGE

        raw_log_level = (os.getenv("FINANCE_LOG_LEVEL") or DEFAULT_LOG_LEVEL).strip().upper()
        if raw_log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raw_log_level = DEFAULT_LOG_LEVEL

        return cls(
            data_file=Path(raw_data_file),
            export_dir=Path(raw_export_dir),
            language=raw_lang,
            log_level=raw_log_level,
        )


def configure_logging(level: str = DEFAULT_LOG_LEVEL) -> logging.Logger:
    """Configure package-level logging once and return the root package logger."""
    logger = logging.getLogger("personal_finance")
    numeric_level = getattr(logging, level.upper(), logging.WARNING)
    logger.setLevel(numeric_level)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        logger.addHandler(handler)

    return logger
