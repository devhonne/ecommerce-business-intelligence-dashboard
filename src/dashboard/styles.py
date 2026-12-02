"""Custom CSS styling, theme tokens, and reusable layout components for Streamlit."""

from __future__ import annotations

import html
import streamlit as st

COLOR_PALETTE: tuple[str, ...] = (
    "#38BDF8",  # Sky blue
    "#34D399",  # Emerald
    "#A78BFA",  # Violet
    "#FBBF24",  # Amber
    "#FB7185",  # Rose
    "#2DD4BF",  # Teal
)


def inject_custom_css() -> None:
    """Inject responsive modern BI dashboard styles into the Streamlit app."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            padding-left: 2rem;
            padding-right: 2rem;
            max-width: 1480px;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0F172A 0%, #0B1120 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.14);
        }
        .bi-hero {
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.96) 0%, rgba(30, 41, 59, 0.90) 100%);
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.25rem;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            box-shadow: 0 10px 25px rgba(2, 6, 23, 0.35);
        }
        .bi-hero-title {
            font-size: 1.65rem;
            font-weight: 700;
            color: #F8FAFC;
            margin: 0;
            letter-spacing: -0.02em;
        }
        .bi-hero-subtitle {
            font-size: 0.92rem;
            color: #94A3B8;
            margin: 0.25rem 0 0 0;
        }
        .bi-status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(52, 211, 153, 0.35);
            color: #6EE7B7;
            padding: 0.4rem 0.85rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            white-space: nowrap;
        }
        .bi-kpi-card {
            background: linear-gradient(160deg, rgba(17, 24, 39, 0.95) 0%, rgba(15, 23, 42, 0.98) 100%);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-top: 3px solid var(--accent-color, #38BDF8);
            border-radius: 14px;
            padding: 1rem 1.1rem;
            min-height: 118px;
            transition: transform 0.18s ease, border-color 0.18s ease;
            box-shadow: 0 6px 18px rgba(2, 6, 23, 0.28);
        }
        .bi-kpi-card:hover {
            transform: translateY(-2px);
            border-color: rgba(56, 189, 248, 0.42);
        }
        .bi-kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #94A3B8;
            margin-bottom: 0.45rem;
        }
        .bi-kpi-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #F8FAFC;
            line-height: 1.15;
            margin-bottom: 0.4rem;
        }
        .bi-kpi-sub {
            font-size: 0.8rem;
            color: #CBD5E1;
        }
        .bi-section-title {
            font-size: 1.05rem;
            font-weight: 600;
            color: #E2E8F0;
            margin: 0.4rem 0 0.65rem 0;
        }
        .bi-empty-state {
            background: rgba(15, 23, 42, 0.78);
            border: 1px dashed rgba(148, 163, 184, 0.35);
            border-radius: 14px;
            padding: 2.2rem 1.5rem;
            text-align: center;
            margin: 1rem 0;
        }
        .bi-empty-state h4 {
            color: #F8FAFC;
            margin: 0 0 0.4rem 0;
        }
        .bi-empty-state p {
            color: #94A3B8;
            margin: 0;
            font-size: 0.92rem;
        }
        div[data-testid="stTabs"] button[role="tab"] {
            font-weight: 600;
            padding: 0.55rem 1rem;
        }
        @media (max-width: 900px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .bi-kpi-value {
                font-size: 1.35rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(database_name: str, total_db_rows: int) -> None:
    """Render the executive header banner with PostgreSQL connectivity status."""
    safe_db = html.escape(database_name)
    st.markdown(
        f"""
        <div class="bi-hero">
            <div>
                <h1 class="bi-hero-title">E-Commerce Sales &amp; Business Intelligence</h1>
                <p class="bi-hero-subtitle">
                    Live PostgreSQL analytics covering revenue performance, category profitability,
                    regional trends, and customer RFM segmentation.
                </p>
            </div>
            <div class="bi-status-pill">
                <span>&#9679;</span>
                <span>PostgreSQL: {safe_db} ({total_db_rows:,} orders)</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, message: str) -> None:
    """Render a clean styled empty-state notice when a query slice returns no data."""
    st.markdown(
        f"""
        <div class="bi-empty-state">
            <h4>{html.escape(title)}</h4>
            <p>{html.escape(message)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
