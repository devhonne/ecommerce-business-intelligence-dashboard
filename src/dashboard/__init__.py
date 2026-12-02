"""Modular Streamlit dashboard UI, filters, KPI cards, and Plotly visualizations."""

from src.dashboard.charts import (
    build_category_sales_chart,
    build_category_treemap,
    build_customer_rfm_chart,
    build_discount_profitability_chart,
    build_empty_figure,
    build_monthly_trend_chart,
    build_payment_method_chart,
    build_regional_performance_chart,
    build_top_products_chart,
)
from src.dashboard.filters import render_sidebar_filters
from src.dashboard.kpis import build_kpi_cards, format_currency, format_integer, render_kpi_cards
from src.dashboard.styles import inject_custom_css, render_empty_state, render_header

__all__ = [
    "build_category_sales_chart",
    "build_category_treemap",
    "build_customer_rfm_chart",
    "build_discount_profitability_chart",
    "build_empty_figure",
    "build_kpi_cards",
    "build_monthly_trend_chart",
    "build_payment_method_chart",
    "build_regional_performance_chart",
    "build_top_products_chart",
    "format_currency",
    "format_integer",
    "inject_custom_css",
    "render_empty_state",
    "render_header",
    "render_kpi_cards",
    "render_sidebar_filters",
]
