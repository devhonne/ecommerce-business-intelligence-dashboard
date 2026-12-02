"""Application configuration, directory paths, and environment loading."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR: Path = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class DatabaseConfig:
    """PostgreSQL connection configuration."""

    host: str
    port: int
    database: str
    user: str
    password: str
    database_url: str | None = None
    sslmode: str | None = None

    @property
    def sqlalchemy_url(self) -> str:
        """Return a valid SQLAlchemy PostgreSQL connection URL."""
        if self.database_url:
            url = self.database_url.strip()
            if url.startswith("postgres://"):
                url = "postgresql+psycopg2://" + url[len("postgres://") :]
            elif url.startswith("postgresql://"):
                url = "postgresql+psycopg2://" + url[len("postgresql://") :]
        else:
            encoded_user = quote_plus(self.user)
            encoded_password = quote_plus(self.password)
            url = (
                f"postgresql+psycopg2://{encoded_user}:{encoded_password}"
                f"@{self.host}:{self.port}/{self.database}"
            )

        if self.sslmode and "sslmode=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}sslmode={quote_plus(self.sslmode)}"
        return url

    def admin_url(self, admin_db: str = "postgres") -> str:
        """Return a SQLAlchemy URL targeting an administrative database."""
        encoded_user = quote_plus(self.user)
        encoded_password = quote_plus(self.password)
        url = (
            f"postgresql+psycopg2://{encoded_user}:{encoded_password}"
            f"@{self.host}:{self.port}/{admin_db}"
        )
        if self.sslmode:
            url = f"{url}?sslmode={quote_plus(self.sslmode)}"
        return url


@dataclass(frozen=True)
class AppConfig:
    """Top-level application configuration."""

    base_dir: Path
    raw_data_dir: Path
    processed_data_dir: Path
    raw_data_path: Path
    clean_data_path: Path
    audit_report_path: Path
    sample_row_count: int
    random_seed: int
    log_level: str
    db: DatabaseConfig


def _get_setting(key: str, default: str | None = None) -> str | None:
    """Read a setting from environment variables, falling back to Streamlit secrets."""
    env_val = os.getenv(key)
    if env_val is not None and env_val != "":
        return env_val

    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
        if "postgres" in st.secrets and key in st.secrets["postgres"]:
            return str(st.secrets["postgres"][key])
    except Exception:
        pass

    return default


def _parse_int(value: str | None, default: int, name: str) -> int:
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer, got {value!r}") from exc


def get_config() -> AppConfig:
    """Load and validate application configuration from env vars or Streamlit secrets."""
    raw_dir = BASE_DIR / "data" / "raw"
    processed_dir = BASE_DIR / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    raw_filename = _get_setting("RAW_DATA_FILENAME", "ecommerce_orders_raw.csv") or "ecommerce_orders_raw.csv"
    clean_filename = _get_setting("CLEAN_DATA_FILENAME", "ecommerce_orders_clean.csv") or "ecommerce_orders_clean.csv"

    db_config = DatabaseConfig(
        host=_get_setting("PGHOST", "localhost") or "localhost",
        port=_parse_int(_get_setting("PGPORT"), 5432, "PGPORT"),
        database=_get_setting("PGDATABASE", "ecommerce_bi") or "ecommerce_bi",
        user=_get_setting("PGUSER", "postgres") or "postgres",
        password=_get_setting("PGPASSWORD", "") or "",
        database_url=_get_setting("DATABASE_URL") or None,
        sslmode=_get_setting("PGSSLMODE") or None,
    )

    return AppConfig(
        base_dir=BASE_DIR,
        raw_data_dir=raw_dir,
        processed_data_dir=processed_dir,
        raw_data_path=raw_dir / raw_filename,
        clean_data_path=processed_dir / clean_filename,
        audit_report_path=processed_dir / "cleaning_audit_report.json",
        sample_row_count=_parse_int(_get_setting("SAMPLE_ROW_COUNT"), 6000, "SAMPLE_ROW_COUNT"),
        random_seed=_parse_int(_get_setting("RANDOM_SEED"), 42, "RANDOM_SEED"),
        log_level=(_get_setting("LOG_LEVEL", "INFO") or "INFO").upper(),
        db=db_config,
    )
