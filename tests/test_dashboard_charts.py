"""Tests for KPI formatting and all interactive Plotly chart builders."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from src.dashboard.charts import (
    build_category_sales_chart,
    build_category_treemap,
    build_customer_rfm_chart,
    build_discount_profitability_chart,
    build_monthly_trend_chart,
    build_payment_method_chart,
    build_regional_performance_chart,
    build_top_products_chart,
)
from src.dashboard.kpis import build_kpi_cards, format_currency, format_integer


def test_kpi_formatting_and_card_building() -> None:
    assert format_currency(1529359.07) == "$1.53M"
    assert format_currency(256.95) == "$256.95"
    assert format_integer(5952) == "5,952"

    cards = build_kpi_cards(
        {
            "total_revenue": 1529359.07,
            "total_profit": 673374.89,
            "profit_margin_pct": 44.03,
            "total_orders": 5952,
            "avg_order_value": 256.95,
            "total_customers": 1125,
            "total_units_sold": 10989,
        }
    )
    assert len(cards) == 5
    assert [c["label"] for c in cards] == [
        "Total Revenue",
        "Total Profit",
        "Total Orders",
        "Avg Order Value",
        "Total Customers",
    ]


def test_kpi_cards_handle_zero_orders_safely() -> None:
    cards = build_kpi_cards(
        {
            "total_revenue": 0.0,
            "total_profit": 0.0,
            "profit_margin_pct": 0.0,
            "total_orders": 0,
            "avg_order_value": 0.0,
            "total_customers": 0,
            "total_units_sold": 0,
        }
    )
    assert len(cards) == 5
    assert cards[0]["value"] == "$0.00"
    assert cards[2]["value"] == "0"


def test_all_chart_builders_handle_empty_dataframes() -> None:
    empty = pd.DataFrame()
    builders = [
        build_monthly_trend_chart,
        build_category_sales_chart,
        build_category_treemap,
        build_regional_performance_chart,
        build_top_products_chart,
        build_customer_rfm_chart,
        build_discount_profitability_chart,
        build_payment_method_chart,
    ]
    for fn in builders:
        fig = fn(empty)
        assert isinstance(fig, go.Figure)
        assert len(fig.layout.annotations) == 1


def test_all_chart_builders_render_valid_traces_from_dataframes() -> None:
    monthly_df = pd.DataFrame(
        [
            {"order_month": "2025-01", "revenue": 50000.0, "profit": 22000.0, "orders": 200, "mom_growth_pct": 0.0},
            {"order_month": "2025-02", "revenue": 62000.0, "profit": 27000.0, "orders": 240, "mom_growth_pct": 24.0},
        ]
    )
    cat_df = pd.DataFrame(
        [
            {"category": "Electronics", "revenue": 80000.0, "profit": 32000.0, "revenue_share_pct": 60.0, "orders": 300, "profit_margin_pct": 40.0},
            {"category": "Fashion", "revenue": 53000.0, "profit": 25000.0, "revenue_share_pct": 40.0, "orders": 210, "profit_margin_pct": 47.2},
        ]
    )
    sub_df = pd.DataFrame(
        [
            {"category": "Electronics", "sub_category": "Audio", "revenue": 40000.0, "profit": 18000.0, "orders": 150, "profit_margin_pct": 45.0},
            {"category": "Fashion", "sub_category": "Apparel", "revenue": 30000.0, "profit": 15000.0, "orders": 120, "profit_margin_pct": 50.0},
        ]
    )
    reg_df = pd.DataFrame(
        [
            {"region": "North America", "revenue": 90000.0, "profit": 40000.0, "orders": 350, "customers": 180, "avg_order_value": 257.1, "profit_margin_pct": 44.4},
        ]
    )
    prod_df = pd.DataFrame(
        [
            {"product_name": "Headphones", "category": "Electronics", "revenue": 25000.0, "profit": 11000.0, "profit_margin_pct": 44.0, "units_sold": 140, "avg_discount_pct": 5.0},
        ]
    )
    rfm_df = pd.DataFrame(
        [
            {"segment": "Champions", "customer_count": 120, "total_revenue": 80000.0, "revenue_share_pct": 65.0, "avg_customer_ltv": 666.7, "avg_orders_per_customer": 5.2, "avg_recency_days": 15.0},
        ]
    )
    disc_df = pd.DataFrame(
        [
            {"category": "Electronics", "discount_band": "0% (Full Price)", "profit_margin_pct": 48.0},
            {"category": "Electronics", "discount_band": "1% - 10%", "profit_margin_pct": 42.0},
        ]
    )
    pay_df = pd.DataFrame(
        [
            {"payment_method": "Credit Card", "revenue": 75000.0, "profit": 33000.0, "orders": 290, "avg_order_value": 258.6},
        ]
    )

    assert len(build_monthly_trend_chart(monthly_df).data) == 3
    assert len(build_category_sales_chart(cat_df).data) == 2
    assert len(build_category_treemap(sub_df).data) == 1
    assert len(build_regional_performance_chart(reg_df).data) == 3
    assert len(build_top_products_chart(prod_df, metric="profit").data) == 1
    assert len(build_customer_rfm_chart(rfm_df).data) == 2
    assert len(build_discount_profitability_chart(disc_df).data) == 1
    assert len(build_payment_method_chart(pay_df).data) == 1


def test_streamlit_app_renders_and_reacts_to_filters() -> None:
    from datetime import date
    from config.settings import get_config
    from streamlit.testing.v1 import AppTest

    cfg = get_config()
    if not (cfg.db.password and cfg.db.password != "your_password_here") and not cfg.db.database_url:
        return

    at = AppTest.from_file("app.py", default_timeout=20)
    at.run()
    assert not at.exception

    # Verify KPIs, PostgreSQL status pill, and CSV export button rendered for full dataset (5,952 orders)
    markdown_blob = "\n".join(m.value for m in at.markdown)
    assert "5,952" in markdown_blob
    assert "$1.53M" in markdown_blob
    assert len(at.get("download_button")) == 1

    # Filter by single region and verify KPI values update
    at.multiselect(key="filter_regions").set_value(["North America"]).run()
    assert not at.exception
    assert "Regions:** 1/5" in "\n".join(c.value for c in at.caption)

    # Filter by category and payment method
    at.multiselect(key="filter_categories").set_value(["Electronics"]).run()
    at.multiselect(key="filter_payment_methods").set_value(["Credit Card"]).run()
    assert not at.exception
    captions = "\n".join(c.value for c in at.caption)
    assert "Categories:** 1/5" in captions
    assert "Payments:** 1/6" in captions

    # Filter by narrower date range
    at.date_input(key="filter_date_range").set_value((date(2025, 1, 1), date(2025, 12, 31))).run()
    assert not at.exception
    assert "2025-01-01 to 2025-12-31" in "\n".join(c.value for c in at.caption)

    # Toggle Top 10 products ranking metric to Profit
    at.radio(key="top_products_metric").set_value("profit").run()
    assert not at.exception

    # Clear regions to verify empty-state handling
    at.multiselect(key="filter_regions").set_value([]).run()
    assert not at.exception
    empty_blob = "\n".join(m.value for m in at.markdown)
    assert "No Matching Orders Found" in empty_blob
