"""Sidebar filter controls and session-state management for the BI dashboard."""

from __future__ import annotations

from datetime import date

import streamlit as st

from src.database.repository import FilterMetadata
from src.queries.analytics_queries import DashboardFilters


def _reset_filter_state(metadata: FilterMetadata) -> None:
    st.session_state["filter_date_range"] = (metadata.min_date, metadata.max_date)
    st.session_state["filter_regions"] = list(metadata.regions)
    st.session_state["filter_categories"] = list(metadata.categories)
    st.session_state["filter_payment_methods"] = list(metadata.payment_methods)


def render_sidebar_filters(metadata: FilterMetadata) -> DashboardFilters:
    """Render interactive sidebar filters and return validated DashboardFilters."""
    with st.sidebar:
        st.markdown("### Dashboard Controls")
        st.caption("All KPIs and charts query PostgreSQL dynamically based on these filters.")

        if "filter_date_range" not in st.session_state:
            _reset_filter_state(metadata)

        if st.button("Reset All Filters", use_container_width=True):
            _reset_filter_state(metadata)
            st.rerun()

        st.divider()

        raw_date_val = st.date_input(
            "Order Date Range",
            value=st.session_state["filter_date_range"],
            min_value=metadata.min_date,
            max_value=metadata.max_date,
            key="filter_date_range",
        )

        # Handle intermediate single-date selection gracefully while user picks range
        if isinstance(raw_date_val, (tuple, list)):
            if len(raw_date_val) == 2:
                start_date, end_date = raw_date_val[0], raw_date_val[1]
            elif len(raw_date_val) == 1:
                start_date = end_date = raw_date_val[0]
            else:
                start_date, end_date = metadata.min_date, metadata.max_date
        elif isinstance(raw_date_val, date):
            start_date = end_date = raw_date_val
        else:
            start_date, end_date = metadata.min_date, metadata.max_date

        if start_date > end_date:
            start_date, end_date = end_date, start_date

        selected_regions = st.multiselect(
            "Region",
            options=metadata.regions,
            key="filter_regions",
            placeholder="Select one or more regions",
        )

        selected_categories = st.multiselect(
            "Product Category",
            options=metadata.categories,
            key="filter_categories",
            placeholder="Select one or more categories",
        )

        selected_payments = st.multiselect(
            "Payment Method",
            options=metadata.payment_methods,
            key="filter_payment_methods",
            placeholder="Select one or more payment methods",
        )

        st.divider()
        st.caption(
            f"**Active Window:** {start_date.isoformat()} to {end_date.isoformat()}\n\n"
            f"**Regions:** {len(selected_regions)}/{len(metadata.regions)}  |  "
            f"**Categories:** {len(selected_categories)}/{len(metadata.categories)}  |  "
            f"**Payments:** {len(selected_payments)}/{len(metadata.payment_methods)}"
        )

    return DashboardFilters(
        start_date=start_date,
        end_date=end_date,
        regions=tuple(selected_regions),
        categories=tuple(selected_categories),
        payment_methods=tuple(selected_payments),
    )
