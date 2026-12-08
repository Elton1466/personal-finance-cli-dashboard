"""Domain and persistence exception hierarchy for Personal Finance CLI."""


class FinanceError(Exception):
    """Base exception for all application-specific errors."""


class ValidationError(FinanceError):
    """Raised when domain or user input violates business constraints."""


class NotFoundError(FinanceError):
    """Raised when a requested transaction, budget, or goal does not exist."""


class DataLoadError(FinanceError):
    """Raised when persisted ledger data cannot be read or parsed safely."""


class DataSaveError(FinanceError):
    """Raised when persisted ledger data cannot be written atomically."""


class CsvImportError(FinanceError):
    """Raised when a CSV import file cannot be read or has an unsupported format."""
