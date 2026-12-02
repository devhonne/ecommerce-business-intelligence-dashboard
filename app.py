"""Streamlit entrypoint for the E-Commerce Sales & Business Intelligence Dashboard."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from config.settings import get_config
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
from src.dashboard.filters import render_sidebar_filters
from src.dashboard.kpis import render_kpi_cards
from src.dashboard.styles import inject_custom_css, render_empty_state, render_header
from src.database.connection import DatabaseManager
from src.database.repository import EcommerceRepository, FilterMetadata
from src.exceptions import DatabaseConnectionError, QueryExecutionError
from src.queries.analytics_queries import AnalyticsQueryService, DashboardFilters


st.set_page_config(
    page_title="E-Commerce Sales & BI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_db_manager() -> DatabaseManager:
    """Initialize and cache a pooled PostgreSQL DatabaseManager."""
    cfg = get_config()
    manager = DatabaseManager(cfg.db)
    manager.verify_connection()
    return manager


@st.cache_data(ttl=300, show_spinner=False)
def fetch_metadata_and_count() -> tuple[FilterMetadata, int]:
    """Load filter bounds and total record count from PostgreSQL."""
    manager = get_db_manager()
    repo = EcommerceRepository(manager)
    return repo.get_filter_metadata(), repo.get_order_count()


@st.cache_data(ttl=120, show_spinner=False)
def fetch_dashboard_analytics(
    filters: DashboardFilters, top_metric: str = "revenue"
) -> dict[str, object]:
    """Execute all parameterized SQL analytics queries for the current filter slice."""
    service = AnalyticsQueryService(get_db_manager().engine)
    return {
        "kpis": service.get_kpi_summary(filters),
        "monthly": service.get_monthly_revenue_trend(filters),
        "category": service.get_sales_by_category(filters),
        "subcategory": service.get_sales_by_subcategory(filters),
        "regional": service.get_regional_sales_analysis(filters),
        "top_products": service.get_top_10_products(filters, sort_by=top_metric),
        "rfm": service.get_customer_segmentation(filters),
        "profit_discount": service.get_profit_analysis(filters),
        "payment": service.get_payment_method_breakdown(filters),
        "orders_sample": service.get_filtered_orders(filters, limit=500),
    }


def _load_audit_report(audit_path: Path) -> dict | None:
    if not audit_path.exists():
        return None
    try:
        return json.loads(audit_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def main() -> None:
    inject_custom_css()
    cfg = get_config()

    try:
        with st.spinner("Connecting to PostgreSQL analytics warehouse..."):
            metadata, total_db_rows = fetch_metadata_and_count()
    except DatabaseConnectionError as exc:
        st.error(
            f"**PostgreSQL Connection Error:** {exc}\n\n"
            "Verify PostgreSQL is running, `.env` credentials are valid, and "
            "`python scripts/run_etl.py` has been executed."
        )
        if st.button("Retry Database Connection"):
            st.cache_resource.clear()
            st.cache_data.clear()
            st.rerun()
        return

    render_header(database_name=cfg.db.database, total_db_rows=total_db_rows)
    filters = render_sidebar_filters(metadata)

    if "top_products_metric" not in st.session_state:
        st.session_state["top_products_metric"] = "revenue"

    try:
        with st.spinner("Running live SQL analytics queries..."):
            data = fetch_dashboard_analytics(
                filters, top_metric=st.session_state["top_products_metric"]
            )
    except QueryExecutionError as exc:
        st.error(f"**SQL Query Error:** {exc}")
        return

    kpis: dict = data["kpis"]  # type: ignore[assignment]
    render_kpi_cards(kpis)
    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

    if int(kpis.get("total_orders", 0)) == 0:
        render_empty_state(
            "No Matching Orders Found",
            "Your active filter combination returned 0 records from PostgreSQL. "
            "Adjust the date range or select at least one region, category, and payment method.",
        )
        return

    tab_overview, tab_products, tab_customers, tab_explorer = st.tabs(
        [
            "Executive Overview",
            "Products & Profitability",
            "Customer Segmentation",
            "Data Explorer & Audit",
        ]
    )

    with tab_overview:
        st.plotly_chart(
            build_monthly_trend_chart(data["monthly"]),  # type: ignore[arg-type]
            use_container_width=True,
        )
        col_left, col_right = st.columns(2, gap="medium")
        with col_left:
            st.plotly_chart(
                build_category_sales_chart(data["category"]),  # type: ignore[arg-type]
                use_container_width=True,
            )
        with col_right:
            st.plotly_chart(
                build_regional_performance_chart(data["regional"]),  # type: ignore[arg-type]
                use_container_width=True,
            )

        st.plotly_chart(
            build_category_treemap(data["subcategory"]),  # type: ignore[arg-type]
            use_container_width=True,
        )

    with tab_products:
        metric_choice = st.radio(
            "Rank Top 10 Products By:",
            options=["revenue", "profit"],
            format_func=lambda m: "Revenue ($)" if m == "revenue" else "Profit ($)",
            horizontal=True,
            key="top_products_metric",
        )

        st.plotly_chart(
            build_top_products_chart(data["top_products"], metric=metric_choice),  # type: ignore[arg-type]
            use_container_width=True,
        )

        col_p1, col_p2 = st.columns(2, gap="medium")
        with col_p1:
            st.plotly_chart(
                build_discount_profitability_chart(data["profit_discount"]),  # type: ignore[arg-type]
                use_container_width=True,
            )
        with col_p2:
            st.plotly_chart(
                build_payment_method_chart(data["payment"]),  # type: ignore[arg-type]
                use_container_width=True,
            )

    with tab_customers:
        rfm_df: pd.DataFrame = data["rfm"]  # type: ignore[assignment]
        st.plotly_chart(build_customer_rfm_chart(rfm_df), use_container_width=True)
        st.markdown('<div class="bi-section-title">RFM Segment Performance Table</div>', unsafe_allow_html=True)
        if not rfm_df.empty:
            display_rfm = rfm_df.rename(
                columns={
                    "segment": "Segment",
                    "customer_count": "Customers",
                    "total_revenue": "Total Revenue ($)",
                    "total_profit": "Total Profit ($)",
                    "avg_customer_ltv": "Avg LTV ($)",
                    "avg_orders_per_customer": "Avg Orders",
                    "avg_recency_days": "Avg Recency (Days)",
                    "revenue_share_pct": "Revenue Share (%)",
                }
            )
            st.dataframe(display_rfm, use_container_width=True, hide_index=True)

    with tab_explorer:
        orders_df: pd.DataFrame = data["orders_sample"]  # type: ignore[assignment]
        st.markdown(
            f'<div class="bi-section-title">Filtered Order Transactions (Showing latest {len(orders_df):,} rows)</div>',
            unsafe_allow_html=True,
        )
        if not orders_df.empty:
            csv_bytes = orders_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Filtered Orders (CSV)",
                data=csv_bytes,
                file_name="ecommerce_filtered_orders.csv",
                mime="text/csv",
            )
            st.dataframe(orders_df, use_container_width=True, hide_index=True)

        audit = _load_audit_report(cfg.audit_report_path)
        if audit:
            st.divider()
            st.markdown('<div class="bi-section-title">Data Cleaning & Quality Audit Report</div>', unsafe_allow_html=True)
            a1, a2, a3, a4 = st.columns(4)
            a1.metric("Raw Rows Ingested", f"{audit['raw_row_count']:,}")
            a2.metric("Clean Rows Loaded", f"{audit['clean_row_count']:,}")
            a3.metric("Retention Rate", f"{audit['retention_rate_pct']}%")
            a4.metric("Duplicates Dropped", f"{audit['duplicates_removed']:,}")


if __name__ == "__main__":
    main()
