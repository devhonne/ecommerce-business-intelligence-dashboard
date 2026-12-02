"""Domain-specific exceptions for the E-Commerce BI platform."""


class EcommerceBIError(Exception):
    """Base exception for all E-Commerce BI application errors."""


class DataGenerationError(EcommerceBIError):
    """Raised when synthetic dataset generation fails."""


class DataValidationError(EcommerceBIError):
    """Raised when input or cleaned data fails schema or quality checks."""


class DatabaseConnectionError(EcommerceBIError):
    """Raised when connecting to or initializing PostgreSQL fails."""


class QueryExecutionError(EcommerceBIError):
    """Raised when a SQL analytics query fails to execute."""
