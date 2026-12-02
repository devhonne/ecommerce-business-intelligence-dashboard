"""PostgreSQL engine lifecycle, database provisioning, and health verification."""

from __future__ import annotations

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from config.settings import DatabaseConfig
from src.exceptions import DatabaseConnectionError
from src.logging_config import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """Manages SQLAlchemy engine creation and PostgreSQL database readiness."""

    def __init__(self, db_config: DatabaseConfig) -> None:
        self.config = db_config
        self._engine: Engine | None = None

    @property
    def engine(self) -> Engine:
        """Return lazily initialized SQLAlchemy Engine."""
        if self._engine is None:
            self._engine = create_engine(
                self.config.sqlalchemy_url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                future=True,
            )
        return self._engine

    def ensure_database_exists(self) -> None:
        """Create the target PostgreSQL database if it does not yet exist."""
        if self.config.database_url:
            # When an explicit DATABASE_URL is supplied, verify connectivity directly.
            self.verify_connection()
            return

        admin_engine = create_engine(
            self.config.admin_url("postgres"),
            isolation_level="AUTOCOMMIT",
            pool_pre_ping=True,
            future=True,
        )
        try:
            with admin_engine.connect() as conn:
                exists = conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :dbname"),
                    {"dbname": self.config.database},
                ).scalar()
                if not exists:
                    safe_db_name = self.config.database.replace('"', '""')
                    conn.execute(text(f'CREATE DATABASE "{safe_db_name}"'))
                    logger.info("Created PostgreSQL database '%s'.", self.config.database)
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                f"Unable to connect to PostgreSQL server at {self.config.host}:{self.config.port} "
                f"as user '{self.config.user}'. Verify PostgreSQL is running and credentials in "
                f".env are valid. Original error: {exc}"
            ) from exc
        finally:
            admin_engine.dispose()

    def verify_connection(self) -> tuple[bool, str]:
        """Verify active connectivity to the configured PostgreSQL database."""
        try:
            with self.engine.connect() as conn:
                version = conn.execute(text("SELECT version()")).scalar()
            return True, str(version)
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                f"Failed to connect to PostgreSQL database '{self.config.database}' at "
                f"{self.config.host}:{self.config.port}. Original error: {exc}"
            ) from exc

    def dispose(self) -> None:
        """Close pooled connections cleanly."""
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None
