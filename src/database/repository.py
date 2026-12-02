"""Database repository for schema creation, bulk ingestion, and metadata lookups."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
from psycopg2.extras import execute_values
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.data.validator import REQUIRED_CLEAN_COLUMNS, DataValidator
from src.database.connection import DatabaseManager
from src.exceptions import DatabaseConnectionError
from src.logging_config import get_logger

logger = get_logger(__name__)

SCHEMA_SQL_PATH: Path = Path(__file__).resolve().parent / "schema.sql"


@dataclass(frozen=True)
class FilterMetadata:
    """Available filter boundaries and dimension values from PostgreSQL."""

    min_date: date
    max_date: date
    regions: list[str]
    categories: list[str]
    payment_methods: list[str]


class EcommerceRepository:
    """Handles DDL initialization, transactional order ingestion, and metadata reads."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager
        self.validator = DataValidator()

    def initialize_schema(self, schema_path: Path = SCHEMA_SQL_PATH) -> None:
        """Execute DDL statements from schema.sql to create tables, indexes, and views."""
        if not schema_path.exists():
            raise DatabaseConnectionError(f"Schema file not found: {schema_path}")

        ddl = schema_path.read_text(encoding="utf-8")
        try:
            raw_conn = self.db_manager.engine.raw_connection()
            try:
                with raw_conn.cursor() as cur:
                    cur.execute(ddl)
                raw_conn.commit()
            finally:
                raw_conn.close()
            logger.info("Initialized PostgreSQL schema from %s", schema_path.name)
        except Exception as exc:
            raise DatabaseConnectionError(f"Failed to initialize PostgreSQL schema: {exc}") from exc

    def load_orders(self, clean_df: pd.DataFrame, replace_existing: bool = True) -> int:
        """Validate and upsert cleaned e-commerce orders into PostgreSQL."""
        self.validator.validate(clean_df)
        ordered_cols = list(REQUIRED_CLEAN_COLUMNS)
        df_to_load = clean_df[ordered_cols].copy()

        # Convert Python/Pandas scalar types cleanly for psycopg2
        records = [
            tuple(row)
            for row in df_to_load.itertuples(index=False, name=None)
        ]

        cols_sql = ", ".join(ordered_cols)
        update_assignments = ", ".join(
            f"{col} = EXCLUDED.{col}" for col in ordered_cols if col != "order_id"
        )
        upsert_sql = (
            f"INSERT INTO ecommerce_orders ({cols_sql}) VALUES %s "
            f"ON CONFLICT (order_id) DO UPDATE SET {update_assignments}, "
            f"loaded_at = CURRENT_TIMESTAMP"
        )

        try:
            raw_conn = self.db_manager.engine.raw_connection()
            try:
                with raw_conn.cursor() as cur:
                    if replace_existing:
                        cur.execute("TRUNCATE TABLE ecommerce_orders;")
                    execute_values(cur, upsert_sql, records, page_size=1000)
                raw_conn.commit()
            finally:
                raw_conn.close()
            logger.info(
                "Loaded %d cleaned orders into PostgreSQL (replace_existing=%s).",
                len(records),
                replace_existing,
            )
            return len(records)
        except Exception as exc:
            raise DatabaseConnectionError(f"Failed to load orders into PostgreSQL: {exc}") from exc

    def get_order_count(self) -> int:
        """Return total row count currently stored in ecommerce_orders."""
        try:
            with self.db_manager.engine.connect() as conn:
                count = conn.execute(text("SELECT COUNT(*) FROM ecommerce_orders")).scalar()
            return int(count or 0)
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(f"Failed to query order count: {exc}") from exc

    def get_filter_metadata(self) -> FilterMetadata:
        """Retrieve date bounds and distinct filter dimension values from PostgreSQL."""
        try:
            with self.db_manager.engine.connect() as conn:
                bounds = conn.execute(
                    text("SELECT MIN(order_date) AS min_d, MAX(order_date) AS max_d FROM ecommerce_orders")
                ).mappings().one()

                if bounds["min_d"] is None or bounds["max_d"] is None:
                    raise DatabaseConnectionError(
                        "Table 'ecommerce_orders' is empty. Run ETL pipeline before launching dashboard."
                    )

                regions = [
                    r[0]
                    for r in conn.execute(
                        text("SELECT DISTINCT region FROM ecommerce_orders ORDER BY region")
                    ).all()
                ]
                categories = [
                    r[0]
                    for r in conn.execute(
                        text("SELECT DISTINCT category FROM ecommerce_orders ORDER BY category")
                    ).all()
                ]
                payment_methods = [
                    r[0]
                    for r in conn.execute(
                        text(
                            "SELECT DISTINCT payment_method FROM ecommerce_orders ORDER BY payment_method"
                        )
                    ).all()
                ]

            return FilterMetadata(
                min_date=bounds["min_d"],
                max_date=bounds["max_d"],
                regions=regions,
                categories=categories,
                payment_methods=payment_methods,
            )
        except DatabaseConnectionError:
            raise
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(f"Failed to load filter metadata: {exc}") from exc
