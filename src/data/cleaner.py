"""Pandas and NumPy data cleaning pipeline with audit reporting."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.exceptions import DataValidationError
from src.logging_config import get_logger

logger = get_logger(__name__)

REQUIRED_RAW_COLUMNS: tuple[str, ...] = (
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
)

CANONICAL_REGIONS: dict[str, str] = {
    "north america": "North America",
    "europe": "Europe",
    "asia-pacific": "Asia-Pacific",
    "asia pacific": "Asia-Pacific",
    "latin america": "Latin America",
    "middle east & africa": "Middle East & Africa",
    "middle east and africa": "Middle East & Africa",
}

CANONICAL_CATEGORIES: dict[str, str] = {
    "electronics": "Electronics",
    "home & living": "Home & Living",
    "home and living": "Home & Living",
    "fashion": "Fashion",
    "beauty & personal care": "Beauty & Personal Care",
    "beauty and personal care": "Beauty & Personal Care",
    "sports & outdoors": "Sports & Outdoors",
    "sports and outdoors": "Sports & Outdoors",
}

CANONICAL_PAYMENTS: dict[str, str] = {
    "credit card": "Credit Card",
    "debit card": "Debit Card",
    "paypal": "PayPal",
    "digital wallet": "Digital Wallet",
    "bank transfer": "Bank Transfer",
}


@dataclass
class CleaningAuditReport:
    """Summary of transformations and quality remediations applied during cleaning."""

    raw_row_count: int
    duplicates_removed: int
    invalid_dates_removed: int
    invalid_quantities_or_prices_removed: int
    missing_payment_methods_imputed: int
    missing_costs_imputed: int
    discounts_remediated: int
    clean_row_count: int

    @property
    def total_rows_dropped(self) -> int:
        return self.raw_row_count - self.clean_row_count

    @property
    def retention_rate_pct(self) -> float:
        if self.raw_row_count == 0:
            return 0.0
        return round((self.clean_row_count / self.raw_row_count) * 100.0, 2)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["total_rows_dropped"] = self.total_rows_dropped
        payload["retention_rate_pct"] = self.retention_rate_pct
        return payload

    def save_json(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")


class DataCleaner:
    """Cleans raw e-commerce order data and derives analytical financial metrics."""

    MAX_DISCOUNT_RATE: float = 0.60

    def clean(self, raw_df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningAuditReport]:
        """Clean raw e-commerce transactions using vectorized Pandas/NumPy operations."""
        if raw_df is None or raw_df.empty:
            raise DataValidationError("Raw dataset is empty; cannot run cleaning pipeline.")

        missing_cols = [c for c in REQUIRED_RAW_COLUMNS if c not in raw_df.columns]
        if missing_cols:
            raise DataValidationError(f"Raw dataset missing required columns: {missing_cols}")

        df = raw_df.copy()
        raw_count = len(df)

        # 1. Trim whitespace and normalize identifiers & categorical text
        string_cols = [
            "order_id",
            "customer_id",
            "product_id",
            "product_name",
            "category",
            "sub_category",
            "region",
            "payment_method",
        ]
        for col in string_cols:
            df[col] = df[col].astype("string").str.strip()

        df["region"] = self._normalize_column(df["region"], CANONICAL_REGIONS, default="Unknown")
        df["category"] = self._normalize_column(df["category"], CANONICAL_CATEGORIES, default="Other")
        df["sub_category"] = df["sub_category"].fillna("General").str.title()

        missing_pm_count = int(df["payment_method"].isna().sum() + (df["payment_method"] == "").sum())
        df["payment_method"] = self._normalize_column(
            df["payment_method"], CANONICAL_PAYMENTS, default="Other"
        )

        # 2. Deduplicate by order_id
        before_dedup = len(df)
        df = df.dropna(subset=["order_id", "customer_id", "product_id"])
        df = df.drop_duplicates(subset=["order_id"], keep="first").reset_index(drop=True)
        duplicates_removed = before_dedup - len(df)

        # 3. Parse order_date robustly across mixed formats
        df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce", format="mixed")
        invalid_dates = int(df["order_date"].isna().sum())
        df = df.dropna(subset=["order_date"]).reset_index(drop=True)

        # 4. Coerce numeric columns and filter invalid quantities/prices
        for num_col in ("quantity", "unit_price", "unit_cost", "discount_rate"):
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

        valid_qty_price = (
            df["quantity"].notna()
            & (df["quantity"] > 0)
            & df["unit_price"].notna()
            & (df["unit_price"] > 0)
        )
        invalid_qp_count = int((~valid_qty_price).sum())
        df = df.loc[valid_qty_price].copy()
        df["quantity"] = df["quantity"].round().astype(int)
        df["unit_price"] = df["unit_price"].round(2)

        # 5. Impute missing or negative unit_cost using category median cost-to-price ratio
        bad_cost_mask = df["unit_cost"].isna() | (df["unit_cost"] <= 0)
        missing_costs_count = int(bad_cost_mask.sum())
        if missing_costs_count > 0:
            valid_ratios = df.loc[~bad_cost_mask, "unit_cost"] / df.loc[~bad_cost_mask, "unit_price"]
            global_ratio = float(valid_ratios.median()) if not valid_ratios.empty else 0.52
            cat_ratios = (
                df.loc[~bad_cost_mask]
                .assign(_ratio=valid_ratios)
                .groupby("category")["_ratio"]
                .median()
                .to_dict()
            )
            fallback_ratios = df["category"].map(cat_ratios).fillna(global_ratio)
            df.loc[bad_cost_mask, "unit_cost"] = (
                df.loc[bad_cost_mask, "unit_price"] * fallback_ratios.loc[bad_cost_mask]
            )
        df["unit_cost"] = df["unit_cost"].round(2)

        # 6. Remediate missing or out-of-range discount rates
        bad_disc_mask = (
            df["discount_rate"].isna()
            | (df["discount_rate"] < 0.0)
            | (df["discount_rate"] > self.MAX_DISCOUNT_RATE)
        )
        discounts_remediated = int(bad_disc_mask.sum())
        df["discount_rate"] = df["discount_rate"].fillna(0.0).clip(0.0, self.MAX_DISCOUNT_RATE).round(4)

        # 7. Vectorized financial & calendar feature engineering
        gross_sales = df["quantity"] * df["unit_price"]
        discount_amount = gross_sales * df["discount_rate"]
        revenue = gross_sales - discount_amount
        total_cost = df["quantity"] * df["unit_cost"]
        profit = revenue - total_cost

        df["gross_sales"] = np.round(gross_sales, 2)
        df["discount_amount"] = np.round(discount_amount, 2)
        df["revenue"] = np.round(revenue, 2)
        df["total_cost"] = np.round(total_cost, 2)
        df["profit"] = np.round(profit, 2)
        df["profit_margin_pct"] = np.where(
            df["revenue"] > 0,
            np.round((df["profit"] / df["revenue"]) * 100.0, 2),
            0.0,
        )

        df["order_date"] = df["order_date"].dt.date
        dt_series = pd.to_datetime(df["order_date"])
        df["order_year"] = dt_series.dt.year.astype(int)
        df["order_month"] = dt_series.dt.strftime("%Y-%m")
        df["order_quarter"] = dt_series.dt.to_period("Q").astype(str)

        df = df.sort_values(["order_date", "order_id"]).reset_index(drop=True)

        report = CleaningAuditReport(
            raw_row_count=raw_count,
            duplicates_removed=duplicates_removed,
            invalid_dates_removed=invalid_dates,
            invalid_quantities_or_prices_removed=invalid_qp_count,
            missing_payment_methods_imputed=missing_pm_count,
            missing_costs_imputed=missing_costs_count,
            discounts_remediated=discounts_remediated,
            clean_row_count=len(df),
        )
        logger.info(
            "Cleaned %d -> %d rows (retention %.2f%%, duplicates=%d, bad_dates=%d, bad_qty_price=%d)",
            report.raw_row_count,
            report.clean_row_count,
            report.retention_rate_pct,
            report.duplicates_removed,
            report.invalid_dates_removed,
            report.invalid_quantities_or_prices_removed,
        )
        return df, report

    @staticmethod
    def _normalize_column(
        series: pd.Series, mapping: dict[str, str], default: str
    ) -> pd.Series:
        cleaned = series.fillna("").astype(str).str.strip()
        lowered = cleaned.str.lower()
        mapped = lowered.map(mapping)
        fallback = np.where(cleaned == "", default, cleaned.str.title())
        return pd.Series(np.where(mapped.notna(), mapped, fallback), index=series.index)
