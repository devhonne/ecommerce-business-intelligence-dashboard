"""KPI formatting helpers and responsive executive KPI card renderer."""

from __future__ import annotations

import html
from typing import Mapping

import streamlit as st


def format_currency(value: float | int) -> str:
    """Format numeric value as USD currency string."""
    val = float(value)
    if abs(val) >= 1_000_000:
        return f"${val / 1_000_000:,.2f}M"
    return f"${val:,.2f}"


def format_integer(value: float | int) -> str:
    """Format count value with thousands separators."""
    return f"{int(round(float(value))):,}"


def format_percentage(value: float | int) -> str:
    """Format percentage value cleanly."""
    return f"{float(value):.2f}%"


def build_kpi_cards(kpi_data: Mapping[str, float | int]) -> list[dict[str, str]]:
    """Build structured display metadata for the 5 core executive KPI cards."""
    revenue = float(kpi_data.get("total_revenue", 0.0))
    profit = float(kpi_data.get("total_profit", 0.0))
    margin_pct = float(kpi_data.get("profit_margin_pct", 0.0))
    orders = int(kpi_data.get("total_orders", 0))
    aov = float(kpi_data.get("avg_order_value", 0.0))
    customers = int(kpi_data.get("total_customers", 0))
    units_sold = int(kpi_data.get("total_units_sold", 0))

    avg_orders_per_cust = (orders / customers) if customers > 0 else 0.0

    return [
        {
            "label": "Total Revenue",
            "value": format_currency(revenue),
            "sub": f"Exact: ${revenue:,.2f} | {format_integer(units_sold)} units",
            "accent": "#38BDF8",
        },
        {
            "label": "Total Profit",
            "value": format_currency(profit),
            "sub": f"Profit Margin: {format_percentage(margin_pct)}",
            "accent": "#34D399",
        },
        {
            "label": "Total Orders",
            "value": format_integer(orders),
            "sub": f"Avg {units_sold / orders:.2f} units/order" if orders > 0 else "No orders in slice",
            "accent": "#A78BFA",
        },
        {
            "label": "Avg Order Value",
            "value": f"${aov:,.2f}",
            "sub": "Net revenue per completed order",
            "accent": "#FBBF24",
        },
        {
            "label": "Total Customers",
            "value": format_integer(customers),
            "sub": f"{avg_orders_per_cust:.2f} orders / customer" if customers > 0 else "No active buyers",
            "accent": "#FB7185",
        },
    ]


def render_kpi_cards(kpi_data: Mapping[str, float | int]) -> None:
    """Render the 5 executive KPI cards across responsive Streamlit columns."""
    cards = build_kpi_cards(kpi_data)
    cols = st.columns(len(cards), gap="medium")
    for col, card in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class="bi-kpi-card" style="--accent-color: {card['accent']};">
                    <div class="bi-kpi-label">{html.escape(card['label'])}</div>
                    <div class="bi-kpi-value">{html.escape(card['value'])}</div>
                    <div class="bi-kpi-sub">{html.escape(card['sub'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
