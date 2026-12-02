"""Unit tests for synthetic data generation, Pandas cleaning, validation, and pipeline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from config.settings import AppConfig, DatabaseConfig
from src.data.cleaner import DataCleaner
from src.data.generator import generate_sample_dataset
from src.data.pipeline import run_data_pipeline
from src.data.validator import REQUIRED_CLEAN_COLUMNS, DataValidator
from src.exceptions import DataGenerationError, DataValidationError


def test_generate_sample_dataset_creates_expected_shape_and_columns(tmp_path: Path) -> None:
    out_csv = tmp_path / "raw.csv"
    df = generate_sample_dataset(n_rows=300, seed=7, output_path=out_csv, inject_anomalies=True)

    assert out_csv.exists()
    assert len(df) > 300  # Includes ~1.5% injected duplicate rows
    assert {"order_id", "order_date", "customer_id", "revenue"}.issubset(df.columns) is False
    assert {"order_id", "order_date", "customer_id", "unit_price", "discount_rate"}.issubset(df.columns)


def test_generate_sample_dataset_rejects_too_few_rows() -> None:
    with pytest.raises(DataGenerationError):
        generate_sample_dataset(n_rows=10)


def test_cleaner_remediates_defects_and_computes_metrics() -> None:
    raw = pd.DataFrame(
        [
            {
                "order_id": "ORD-1",
                "order_date": "2025-01-15",
                "customer_id": "CUST-01",
                "product_id": "PRD-101",
                "product_name": "Headphones",
                "category": "  electronics ",
                "sub_category": "audio",
                "region": "north america ",
                "payment_method": None,
                "quantity": 2,
                "unit_price": 100.0,
                "unit_cost": None,
                "discount_rate": 0.10,
            },
            {
                "order_id": "ORD-1",  # Duplicate
                "order_date": "2025-01-15",
                "customer_id": "CUST-01",
                "product_id": "PRD-101",
                "product_name": "Headphones",
                "category": "Electronics",
                "sub_category": "Audio",
                "region": "North America",
                "payment_method": "Credit Card",
                "quantity": 2,
                "unit_price": 100.0,
                "unit_cost": 50.0,
                "discount_rate": 0.10,
            },
            {
                "order_id": "ORD-2",
                "order_date": "bad-date",  # Invalid date
                "customer_id": "CUST-02",
                "product_id": "PRD-102",
                "product_name": "Monitor",
                "category": "Electronics",
                "sub_category": "Monitors",
                "region": "Europe",
                "payment_method": "PayPal",
                "quantity": 1,
                "unit_price": 300.0,
                "unit_cost": 180.0,
                "discount_rate": 0.0,
            },
            {
                "order_id": "ORD-3",
                "order_date": "2025/02/01",
                "customer_id": "CUST-03",
                "product_id": "PRD-103",
                "product_name": "Keyboard",
                "category": "Electronics",
                "sub_category": "Peripherals",
                "region": "Europe",
                "payment_method": "paypal",
                "quantity": 1,
                "unit_price": 200.0,
                "unit_cost": 100.0,
                "discount_rate": 1.50,  # Out-of-bounds discount -> capped at 0.60
            },
            {
                "order_id": "ORD-4",
                "order_date": "2025-02-02",
                "customer_id": "CUST-04",
                "product_id": "PRD-104",
                "product_name": "SSD",
                "category": "Electronics",
                "sub_category": "Storage",
                "region": "Asia-Pacific",
                "payment_method": "Credit Card",
                "quantity": -1,  # Invalid quantity -> dropped
                "unit_price": 100.0,
                "unit_cost": 50.0,
                "discount_rate": 0.0,
            },
        ]
    )

    clean_df, report = DataCleaner().clean(raw)
    DataValidator().validate(clean_df)

    assert report.raw_row_count == 5
    assert report.duplicates_removed == 1
    assert report.invalid_dates_removed == 1
    assert report.invalid_quantities_or_prices_removed == 1
    assert report.missing_payment_methods_imputed == 1
    assert report.missing_costs_imputed == 1
    assert report.discounts_remediated == 1
    assert report.clean_row_count == 2

    ord1 = clean_df.loc[clean_df["order_id"] == "ORD-1"].iloc[0]
    assert ord1["category"] == "Electronics"
    assert ord1["region"] == "North America"
    assert ord1["payment_method"] == "Other"
    assert ord1["gross_sales"] == 200.0
    assert ord1["discount_amount"] == 20.0
    assert ord1["revenue"] == 180.0
    assert ord1["unit_cost"] == 50.0  # Imputed from Electronics median ratio (100/200 = 0.50)
    assert ord1["profit"] == 80.0

    ord3 = clean_df.loc[clean_df["order_id"] == "ORD-3"].iloc[0]
    assert ord3["payment_method"] == "PayPal"
    assert ord3["discount_rate"] == 0.60
    assert ord3["revenue"] == 80.0


def test_validator_raises_on_invalid_dataframe() -> None:
    df = pd.DataFrame([{"order_id": "ORD-1", "revenue": -5.0}])
    with pytest.raises(DataValidationError):
        DataValidator().validate(df)


def test_run_data_pipeline_end_to_end(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    proc_dir = tmp_path / "processed"
    cfg = AppConfig(
        base_dir=tmp_path,
        raw_data_dir=raw_dir,
        processed_data_dir=proc_dir,
        raw_data_path=raw_dir / "raw.csv",
        clean_data_path=proc_dir / "clean.csv",
        audit_report_path=proc_dir / "audit.json",
        sample_row_count=500,
        random_seed=99,
        log_level="INFO",
        db=DatabaseConfig("localhost", 5432, "ecommerce_bi", "postgres", "pw"),
    )

    clean_df, report = run_data_pipeline(config=cfg)
    assert cfg.raw_data_path.exists()
    assert cfg.clean_data_path.exists()
    assert cfg.audit_report_path.exists()
    assert list(clean_df.columns) == list(REQUIRED_CLEAN_COLUMNS)
    assert report.clean_row_count > 450
