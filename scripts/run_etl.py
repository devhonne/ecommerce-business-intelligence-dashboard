"""CLI entrypoint for executing the full E-Commerce ETL pipeline into PostgreSQL."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import get_config
from src.data.pipeline import run_data_pipeline
from src.database.connection import DatabaseManager
from src.database.repository import EcommerceRepository
from src.exceptions import EcommerceBIError
from src.logging_config import get_logger

logger = get_logger("run_etl")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the E-Commerce BI ETL pipeline (generate/clean -> validate -> PostgreSQL)."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help="Optional path to an existing raw CSV file.",
    )
    parser.add_argument(
        "--regenerate",
        action="store_true",
        help="Force regeneration of synthetic raw sample data.",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Upsert into ecommerce_orders without truncating existing rows.",
    )
    args = parser.parse_args()

    cfg = get_config()
    db_manager = DatabaseManager(cfg.db)
    try:
        clean_df, audit = run_data_pipeline(
            config=cfg,
            raw_csv_path=args.csv,
            force_regenerate=args.regenerate,
        )
        db_manager.ensure_database_exists()
        repo = EcommerceRepository(db_manager)
        repo.initialize_schema()
        loaded_rows = repo.load_orders(clean_df, replace_existing=not args.append)

        logger.info(
            "ETL completed successfully: %d clean rows loaded into '%s' (retention %.2f%%).",
            loaded_rows,
            cfg.db.database,
            audit.retention_rate_pct,
        )
        return 0
    except EcommerceBIError as exc:
        logger.error("ETL pipeline failed: %s", exc)
        return 1
    finally:
        db_manager.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
