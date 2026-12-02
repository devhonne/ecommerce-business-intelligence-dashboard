"""End-to-end data pipeline orchestrating ingestion/generation, cleaning, and validation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from config.settings import AppConfig, get_config
from src.data.cleaner import CleaningAuditReport, DataCleaner
from src.data.generator import generate_sample_dataset
from src.data.validator import DataValidator
from src.logging_config import get_logger

logger = get_logger(__name__)


def run_data_pipeline(
    config: AppConfig | None = None,
    raw_csv_path: Path | None = None,
    force_regenerate: bool = False,
) -> tuple[pd.DataFrame, CleaningAuditReport]:
    """Load or generate raw data, clean it with Pandas, validate it, and persist outputs."""
    cfg = config or get_config()
    input_path = raw_csv_path or cfg.raw_data_path

    if force_regenerate or not input_path.exists():
        logger.info("Generating synthetic dataset at %s (%d rows)...", input_path, cfg.sample_row_count)
        raw_df = generate_sample_dataset(
            n_rows=cfg.sample_row_count,
            seed=cfg.random_seed,
            output_path=input_path,
            inject_anomalies=True,
        )
    else:
        logger.info("Loading existing raw dataset from %s...", input_path)
        raw_df = pd.read_csv(input_path)

    cleaner = DataCleaner()
    clean_df, audit_report = cleaner.clean(raw_df)

    validator = DataValidator()
    validator.validate(clean_df)

    cfg.processed_data_dir.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(cfg.clean_data_path, index=False)
    audit_report.save_json(cfg.audit_report_path)
    logger.info("Persisted cleaned dataset (%d rows) to %s", len(clean_df), cfg.clean_data_path)

    return clean_df, audit_report
