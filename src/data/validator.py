"""Validation rules for cleaned e-commerce datasets before database ingestion."""

from __future__ import annotations

import pandas as pd

from src.exceptions import DataValidationError

REQUIRED_CLEAN_COLUMNS: tuple[str, ...] = (
    "order_id",
    "order_date",
    "customer_id",
    "product_id",
    "product_name",
    "category",
    "sub_category",
    "region",
    "payment_method",
    "quantity",
    "unit_price",
    "unit_cost",
    "discount_rate",
    "gross_sales",
    "discount_amount",
    "revenue",
    "total_cost",
    "profit",
    "profit_margin_pct",
    "order_year",
    "order_month",
    "order_quarter",
)


class DataValidator:
    """Validates cleaned DataFrames against schema and business invariants."""

    def validate(self, df: pd.DataFrame) -> None:
        """Raise DataValidationError if any schema, null, uniqueness, or range check fails."""
        errors: list[str] = []

        if df is None or df.empty:
            raise DataValidationError("Cleaned dataset is empty.")

        missing_cols = [col for col in REQUIRED_CLEAN_COLUMNS if col not in df.columns]
        if missing_cols:
            errors.append(f"Missing required cleaned columns: {missing_cols}")

        if not errors:
            null_counts = df[list(REQUIRED_CLEAN_COLUMNS)].isna().sum()
            cols_with_nulls = null_counts[null_counts > 0].to_dict()
            if cols_with_nulls:
                errors.append(f"Unexpected NULL values found: {cols_with_nulls}")

            if df["order_id"].duplicated().any():
                dup_count = int(df["order_id"].duplicated().sum())
                errors.append(f"Found {dup_count} duplicate order_id values after cleaning.")

            if (df["quantity"] <= 0).any():
                errors.append("Found non-positive quantity values.")

            if (df["unit_price"] <= 0).any():
                errors.append("Found non-positive unit_price values.")

            if (df["unit_cost"] <= 0).any():
                errors.append("Found non-positive unit_cost values.")

            if ((df["discount_rate"] < 0) | (df["discount_rate"] > 0.60)).any():
                errors.append("Found discount_rate values outside [0.0, 0.60].")

            if (df["revenue"] < 0).any():
                errors.append("Found negative revenue values.")

        if errors:
            raise DataValidationError(" | ".join(errors))
