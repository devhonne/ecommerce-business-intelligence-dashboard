"""Synthetic e-commerce dataset generator with realistic anomalies for ETL validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.exceptions import DataGenerationError
from src.logging_config import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class ProductSpec:
    """Catalog product specification."""

    product_id: str
    product_name: str
    category: str
    sub_category: str
    base_price: float
    cost_ratio: float


PRODUCT_CATALOG: tuple[ProductSpec, ...] = (
    # Electronics
    ProductSpec("PRD-101", "Noise-Canceling Wireless Headphones", "Electronics", "Audio", 199.99, 0.54),
    ProductSpec("PRD-102", "4K UltraSharp Monitor 27\"", "Electronics", "Monitors", 389.00, 0.62),
    ProductSpec("PRD-103", "Mechanical Gaming Keyboard", "Electronics", "Peripherals", 119.50, 0.48),
    ProductSpec("PRD-104", "Portable SSD 1TB USB-C", "Electronics", "Storage", 109.00, 0.56),
    ProductSpec("PRD-105", "Smartwatch Pro Series", "Electronics", "Wearables", 279.00, 0.58),
    ProductSpec("PRD-106", "USB-C Multiport Docking Hub", "Electronics", "Accessories", 69.99, 0.42),
    # Home & Living
    ProductSpec("PRD-201", "Ergonomic Mesh Office Chair", "Home & Living", "Furniture", 329.00, 0.55),
    ProductSpec("PRD-202", "HEPA Air Purifier Smart", "Home & Living", "Appliances", 179.00, 0.52),
    ProductSpec("PRD-203", "Espresso Barista Machine", "Home & Living", "Kitchen", 449.00, 0.60),
    ProductSpec("PRD-204", "Bamboo Bedding Queen Set", "Home & Living", "Bedding", 94.00, 0.44),
    ProductSpec("PRD-205", "LED Desk Lamp Wireless Charge", "Home & Living", "Lighting", 58.00, 0.45),
    ProductSpec("PRD-206", "Cast Iron Dutch Oven 6Qt", "Home & Living", "Kitchen", 129.00, 0.50),
    # Fashion
    ProductSpec("PRD-301", "Merino Wool Crewneck Sweater", "Fashion", "Apparel", 89.00, 0.43),
    ProductSpec("PRD-302", "Waterproof Commuter Backpack", "Fashion", "Bags", 115.00, 0.46),
    ProductSpec("PRD-303", "Polarized Aviator Sunglasses", "Fashion", "Eyewear", 135.00, 0.38),
    ProductSpec("PRD-304", "Classic Leather Chelsea Boots", "Fashion", "Footwear", 168.00, 0.51),
    ProductSpec("PRD-305", "Tailored Chino Trousers", "Fashion", "Apparel", 74.00, 0.41),
    # Beauty & Personal Care
    ProductSpec("PRD-401", "Vitamin C Brightening Serum", "Beauty & Personal Care", "Skincare", 48.00, 0.30),
    ProductSpec("PRD-402", "Ionic Fast-Dry Hair Dryer", "Beauty & Personal Care", "Haircare", 149.00, 0.47),
    ProductSpec("PRD-403", "Sonic Electric Toothbrush", "Beauty & Personal Care", "Oral Care", 89.00, 0.42),
    ProductSpec("PRD-404", "Hydrating Barrier Cream", "Beauty & Personal Care", "Skincare", 39.00, 0.32),
    ProductSpec("PRD-405", "Botanical Aromatherapy Diffuser", "Beauty & Personal Care", "Wellness", 54.00, 0.39),
    # Sports & Outdoors
    ProductSpec("PRD-501", "Adjustable Dumbbell Set 50lb", "Sports & Outdoors", "Fitness", 249.00, 0.61),
    ProductSpec("PRD-502", "Insulated Trail Hydration Pack", "Sports & Outdoors", "Outdoor Gear", 84.00, 0.46),
    ProductSpec("PRD-503", "Carbon Trekking Poles Pair", "Sports & Outdoors", "Hiking", 98.00, 0.49),
    ProductSpec("PRD-504", "Pro Grip Eco Yoga Mat", "Sports & Outdoors", "Fitness", 64.00, 0.37),
    ProductSpec("PRD-505", "Ultralight 2-Person Tent", "Sports & Outdoors", "Camping", 219.00, 0.57),
)

REGIONS: tuple[str, ...] = (
    "North America",
    "Europe",
    "Asia-Pacific",
    "Latin America",
    "Middle East & Africa",
)
REGION_WEIGHTS: tuple[float, ...] = (0.36, 0.27, 0.22, 0.09, 0.06)

PAYMENT_METHODS: tuple[str, ...] = (
    "Credit Card",
    "Digital Wallet",
    "PayPal",
    "Debit Card",
    "Bank Transfer",
)
PAYMENT_WEIGHTS: tuple[float, ...] = (0.40, 0.24, 0.17, 0.13, 0.06)


def generate_sample_dataset(
    n_rows: int = 6000,
    seed: int = 42,
    output_path: Path | None = None,
    inject_anomalies: bool = True,
) -> pd.DataFrame:
    """Generate a realistic synthetic e-commerce sales dataset.

    Args:
        n_rows: Number of base order records to generate before anomaly injection.
        seed: Random seed for reproducible output.
        output_path: Optional CSV path to persist the generated raw dataset.
        inject_anomalies: When True, injects realistic data quality defects
            (duplicates, nulls, inconsistent casing, bad dates, outliers)
            to exercise the Pandas cleaning pipeline.

    Returns:
        Raw e-commerce DataFrame.
    """
    if n_rows < 100:
        raise DataGenerationError(f"n_rows must be at least 100, got {n_rows}")

    try:
        rng = np.random.default_rng(seed)

        # Generate 24 months of dates with seasonal Q4 weighting and YoY growth
        date_range = pd.date_range(start="2024-01-01", end="2025-12-31", freq="D")
        day_weights = np.ones(len(date_range), dtype=float)
        months = date_range.month.to_numpy()
        years = date_range.year.to_numpy()
        day_weights[np.isin(months, [11, 12])] *= 1.55
        day_weights[np.isin(months, [6, 7])] *= 1.15
        day_weights[years == 2025] *= 1.22
        day_weights /= day_weights.sum()

        sampled_dates = rng.choice(date_range, size=n_rows, p=day_weights)
        order_dates = pd.to_datetime(sampled_dates).strftime("%Y-%m-%d").tolist()

        # Weighted customer pool (~1,200 customers so repeat & RFM patterns emerge)
        n_customers = max(250, n_rows // 5)
        customer_indices = np.arange(1, n_customers + 1)
        customer_probs = 1.0 / np.power(customer_indices, 0.65)
        customer_probs /= customer_probs.sum()
        chosen_customers = rng.choice(customer_indices, size=n_rows, p=customer_probs)
        customer_ids = [f"CUST-{cid:04d}" for cid in chosen_customers]

        # Sample products
        prod_indices = rng.integers(0, len(PRODUCT_CATALOG), size=n_rows)
        products = [PRODUCT_CATALOG[i] for i in prod_indices]

        regions = rng.choice(REGIONS, size=n_rows, p=REGION_WEIGHTS)
        payment_methods = rng.choice(PAYMENT_METHODS, size=n_rows, p=PAYMENT_WEIGHTS)

        quantities = rng.choice([1, 2, 3, 4, 5], size=n_rows, p=[0.52, 0.25, 0.13, 0.06, 0.04])
        price_noise = rng.normal(loc=1.0, scale=0.04, size=n_rows)
        unit_prices = np.round([p.base_price * n for p, n in zip(products, price_noise)], 2)
        unit_costs = np.round(
            [p.base_price * p.cost_ratio * rng.uniform(0.96, 1.04) for p in products], 2
        )

        # Realistic promotional discount tiers
        discount_rates = rng.choice(
            [0.0, 0.05, 0.10, 0.15, 0.20, 0.30],
            size=n_rows,
            p=[0.46, 0.16, 0.16, 0.11, 0.07, 0.04],
        )

        df = pd.DataFrame(
            {
                "order_id": [f"ORD-{202400000 + i}" for i in range(n_rows)],
                "order_date": order_dates,
                "customer_id": customer_ids,
                "product_id": [p.product_id for p in products],
                "product_name": [p.product_name for p in products],
                "category": [p.category for p in products],
                "sub_category": [p.sub_category for p in products],
                "region": regions,
                "payment_method": payment_methods,
                "quantity": quantities.astype(float),
                "unit_price": unit_prices,
                "unit_cost": unit_costs,
                "discount_rate": discount_rates,
            }
        )

        if inject_anomalies:
            df = _inject_realistic_defects(df, rng)

        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(output_path, index=False)
            logger.info("Saved generated raw dataset (%d rows) to %s", len(df), output_path)

        return df
    except DataGenerationError:
        raise
    except Exception as exc:
        raise DataGenerationError(f"Failed to generate sample dataset: {exc}") from exc


def _inject_realistic_defects(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Inject realistic dirty-data patterns for the cleaning layer to remediate."""
    dirty = df.copy()
    n = len(dirty)

    # 1. Inconsistent casing and extra whitespace
    ws_idx = rng.choice(n, size=max(1, int(n * 0.03)), replace=False)
    dirty.loc[ws_idx, "region"] = "  " + dirty.loc[ws_idx, "region"].str.lower() + " "

    cat_idx = rng.choice(n, size=max(1, int(n * 0.02)), replace=False)
    dirty.loc[cat_idx, "category"] = dirty.loc[cat_idx, "category"].str.upper() + " "

    # 2. Missing payment_method, unit_cost, and discount_rate values
    pm_null_idx = rng.choice(n, size=max(1, int(n * 0.012)), replace=False)
    dirty.loc[pm_null_idx, "payment_method"] = np.nan

    cost_null_idx = rng.choice(n, size=max(1, int(n * 0.01)), replace=False)
    dirty.loc[cost_null_idx, "unit_cost"] = np.nan

    disc_null_idx = rng.choice(n, size=max(1, int(n * 0.015)), replace=False)
    dirty.loc[disc_null_idx, "discount_rate"] = np.nan

    # 3. Invalid quantities and out-of-bounds discounts
    bad_qty_idx = rng.choice(n, size=max(1, int(n * 0.005)), replace=False)
    dirty.loc[bad_qty_idx, "quantity"] = rng.choice([-2, 0], size=len(bad_qty_idx))

    bad_disc_idx = rng.choice(n, size=max(1, int(n * 0.005)), replace=False)
    dirty.loc[bad_disc_idx, "discount_rate"] = rng.choice([-0.10, 1.35], size=len(bad_disc_idx))

    # 4. Mixed date formats and occasional unparseable dates
    slash_date_idx = rng.choice(n, size=max(1, int(n * 0.02)), replace=False)
    dirty.loc[slash_date_idx, "order_date"] = pd.to_datetime(
        dirty.loc[slash_date_idx, "order_date"]
    ).dt.strftime("%Y/%m/%d")

    bad_date_idx = rng.choice(n, size=max(1, int(n * 0.003)), replace=False)
    dirty.loc[bad_date_idx, "order_date"] = "not-a-date"

    # 5. Exact duplicate rows (~1.5%)
    dup_count = max(1, int(n * 0.015))
    dup_rows = dirty.sample(n=dup_count, random_state=int(rng.integers(0, 10000)))
    dirty = pd.concat([dirty, dup_rows], ignore_index=True)

    return dirty.sample(frac=1.0, random_state=42).reset_index(drop=True)
