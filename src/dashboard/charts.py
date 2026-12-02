"""Interactive Plotly figure builders for all E-Commerce BI visualizations."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.dashboard.styles import COLOR_PALETTE

BASE_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(17, 24, 39, 0.85)",
    plot_bgcolor="rgba(15, 23, 42, 0.55)",
    font=dict(family="Inter, Segoe UI, sans-serif", color="#E2E8F0", size=12),
    margin=dict(l=45, r=30, t=62, b=45),
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1.0,
        bgcolor="rgba(0,0,0,0)",
    ),
)


def build_empty_figure(title: str, message: str = "No records match the active filters.") -> go.Figure:
    """Return a clean annotated placeholder figure when a dataset is empty."""
    fig = go.Figure()
    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=380,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        annotations=[
            dict(
                text=message,
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=14, color="#94A3B8"),
            )
        ],
    )
    return fig


def build_monthly_trend_chart(df: pd.DataFrame) -> go.Figure:
    """Build interactive monthly revenue and profit trend chart with MoM growth tooltips."""
    title = "Monthly Revenue & Profit Trends"
    if df is None or df.empty:
        return build_empty_figure(title)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=df["order_month"],
            y=df["revenue"],
            name="Revenue",
            mode="lines+markers",
            line=dict(color="#38BDF8", width=3),
            marker=dict(size=7),
            fill="tozeroy",
            fillcolor="rgba(56, 189, 248, 0.14)",
            customdata=df[["orders", "mom_growth_pct"]],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Revenue: $%{y:,.2f}<br>"
                "Orders: %{customdata[0]:,}<br>"
                "MoM Growth: %{customdata[1]:+.2f}%<extra></extra>"
            ),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=df["order_month"],
            y=df["profit"],
            name="Profit",
            mode="lines+markers",
            line=dict(color="#34D399", width=2.5),
            marker=dict(size=6),
            hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=df["order_month"],
            y=df["orders"],
            name="Orders",
            marker_color="rgba(167, 139, 250, 0.28)",
            hovertemplate="<b>%{x}</b><br>Orders: %{y:,}<extra></extra>",
        ),
        secondary_y=True,
    )

    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=410,
        hovermode="x unified",
    )
    fig.update_xaxes(title_text="Month", tickangle=-35, showgrid=False)
    fig.update_yaxes(
        title_text="USD ($)",
        tickprefix="$",
        gridcolor="rgba(148, 163, 184, 0.12)",
        secondary_y=False,
    )
    fig.update_yaxes(title_text="Orders", showgrid=False, secondary_y=True)
    return fig


def build_category_sales_chart(df: pd.DataFrame) -> go.Figure:
    """Build grouped horizontal bar chart of revenue and profit by product category."""
    title = "Category-Wise Revenue & Profit"
    if df is None or df.empty:
        return build_empty_figure(title)

    ordered = df.sort_values("revenue", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=ordered["category"],
            x=ordered["revenue"],
            name="Revenue",
            orientation="h",
            marker_color="#38BDF8",
            customdata=ordered[["revenue_share_pct", "orders"]],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Revenue: $%{x:,.2f}<br>"
                "Share: %{customdata[0]:.2f}%<br>"
                "Orders: %{customdata[1]:,}<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Bar(
            y=ordered["category"],
            x=ordered["profit"],
            name="Profit",
            orientation="h",
            marker_color="#34D399",
            customdata=ordered[["profit_margin_pct"]],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Profit: $%{x:,.2f}<br>"
                "Margin: %{customdata[0]:.2f}%<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        barmode="group",
        height=400,
    )
    fig.update_xaxes(title_text="USD ($)", tickprefix="$", gridcolor="rgba(148, 163, 184, 0.12)")
    fig.update_yaxes(title_text="", showgrid=False)
    return fig


def build_category_treemap(df: pd.DataFrame) -> go.Figure:
    """Build interactive category -> sub-category revenue treemap."""
    title = "Category & Sub-Category Revenue Hierarchy"
    if df is None or df.empty:
        return build_empty_figure(title)

    fig = px.treemap(
        df,
        path=["category", "sub_category"],
        values="revenue",
        color="profit_margin_pct",
        color_continuous_scale="Tealgrn",
        custom_data=["profit", "orders", "profit_margin_pct"],
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Revenue: $%{value:,.2f}<br>"
            "Profit: $%{customdata[0]:,.2f}<br>"
            "Margin: %{customdata[2]:.2f}%<br>"
            "Orders: %{customdata[1]:,}<extra></extra>"
        )
    )
    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=400,
        coloraxis_colorbar=dict(title="Margin %"),
    )
    return fig


def build_regional_performance_chart(df: pd.DataFrame) -> go.Figure:
    """Build regional revenue, profit, and margin combo chart."""
    title = "Regional Sales Performance & Margin"
    if df is None or df.empty:
        return build_empty_figure(title)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=df["region"],
            y=df["revenue"],
            name="Revenue",
            marker_color="#38BDF8",
            customdata=df[["orders", "customers", "avg_order_value"]],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Revenue: $%{y:,.2f}<br>"
                "Orders: %{customdata[0]:,}<br>"
                "Customers: %{customdata[1]:,}<br>"
                "AOV: $%{customdata[2]:,.2f}<extra></extra>"
            ),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=df["region"],
            y=df["profit"],
            name="Profit",
            marker_color="#34D399",
            hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=df["region"],
            y=df["profit_margin_pct"],
            name="Margin %",
            mode="lines+markers",
            line=dict(color="#FBBF24", width=2.5),
            marker=dict(size=8),
            hovertemplate="<b>%{x}</b><br>Profit Margin: %{y:.2f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        barmode="group",
        height=400,
    )
    fig.update_xaxes(title_text="Region", showgrid=False)
    fig.update_yaxes(
        title_text="USD ($)",
        tickprefix="$",
        gridcolor="rgba(148, 163, 184, 0.12)",
        secondary_y=False,
    )
    fig.update_yaxes(title_text="Margin (%)", ticksuffix="%", showgrid=False, secondary_y=True)
    return fig


def build_top_products_chart(df: pd.DataFrame, metric: str = "revenue") -> go.Figure:
    """Build Top 10 products horizontal bar chart ranked by revenue or profit."""
    metric_col = "profit" if metric == "profit" else "revenue"
    metric_label = "Profit" if metric == "profit" else "Revenue"
    title = f"Top 10 Products by {metric_label}"
    if df is None or df.empty:
        return build_empty_figure(title)

    ordered = df.sort_values(metric_col, ascending=True)
    fig = go.Figure(
        go.Bar(
            y=ordered["product_name"],
            x=ordered[metric_col],
            orientation="h",
            marker=dict(
                color=ordered["profit_margin_pct"],
                colorscale="Viridis",
                colorbar=dict(title="Margin %"),
            ),
            text=[f"${v:,.0f}" for v in ordered[metric_col]],
            textposition="outside",
            customdata=ordered[
                ["category", "revenue", "profit", "profit_margin_pct", "units_sold", "avg_discount_pct"]
            ],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Category: %{customdata[0]}<br>"
                "Revenue: $%{customdata[1]:,.2f}<br>"
                "Profit: $%{customdata[2]:,.2f}<br>"
                "Margin: %{customdata[3]:.2f}%<br>"
                "Units Sold: %{customdata[4]:,}<br>"
                "Avg Discount: %{customdata[5]:.2f}%<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=440,
        showlegend=False,
    )
    fig.update_xaxes(
        title_text=f"{metric_label} ($)",
        tickprefix="$",
        gridcolor="rgba(148, 163, 184, 0.12)",
    )
    fig.update_yaxes(title_text="", showgrid=False)
    return fig


def build_customer_rfm_chart(df: pd.DataFrame) -> go.Figure:
    """Build Customer RFM Segmentation chart comparing revenue share, customer count, and LTV."""
    title = "Customer RFM Segmentation: Revenue vs Customer Base"
    if df is None or df.empty:
        return build_empty_figure(title)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=df["segment"],
            y=df["total_revenue"],
            name="Total Revenue",
            marker_color="#38BDF8",
            customdata=df[["revenue_share_pct", "avg_customer_ltv", "avg_orders_per_customer"]],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Revenue: $%{y:,.2f} (%{customdata[0]:.2f}%)<br>"
                "Avg Customer LTV: $%{customdata[1]:,.2f}<br>"
                "Avg Orders/Customer: %{customdata[2]:.2f}<extra></extra>"
            ),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=df["segment"],
            y=df["customer_count"],
            name="Customers",
            mode="lines+markers+text",
            text=[f"{int(c):,}" for c in df["customer_count"]],
            textposition="top center",
            line=dict(color="#FB7185", width=2.5),
            marker=dict(size=9),
            customdata=df[["avg_recency_days"]],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Customers: %{y:,}<br>"
                "Avg Recency: %{customdata[0]:.1f} days<extra></extra>"
            ),
        ),
        secondary_y=True,
    )

    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=420,
    )
    fig.update_xaxes(title_text="RFM Segment", showgrid=False)
    fig.update_yaxes(
        title_text="Total Revenue ($)",
        tickprefix="$",
        gridcolor="rgba(148, 163, 184, 0.12)",
        secondary_y=False,
    )
    fig.update_yaxes(title_text="Customer Count", showgrid=False, secondary_y=True)
    return fig


def build_discount_profitability_chart(df: pd.DataFrame) -> go.Figure:
    """Build Discount Band vs Profit Margin heatmap across product categories."""
    title = "Discount Impact on Profit Margin (%) by Category"
    if df is None or df.empty:
        return build_empty_figure(title)

    band_order = ["0% (Full Price)", "1% - 10%", "11% - 20%", "21%+"]
    pivot_margin = df.pivot_table(
        index="category",
        columns="discount_band",
        values="profit_margin_pct",
        aggfunc="mean",
    )
    ordered_cols = [c for c in band_order if c in pivot_margin.columns]
    pivot_margin = pivot_margin.reindex(columns=ordered_cols)

    fig = go.Figure(
        data=go.Heatmap(
            z=pivot_margin.values,
            x=list(pivot_margin.columns),
            y=list(pivot_margin.index),
            colorscale="RdYlGn",
            text=[[f"{val:.1f}%" if pd.notna(val) else "N/A" for val in row] for row in pivot_margin.values],
            texttemplate="%{text}",
            colorbar=dict(title="Margin %"),
            hovertemplate=(
                "Category: %{y}<br>"
                "Discount Band: %{x}<br>"
                "Profit Margin: %{z:.2f}%<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=410,
    )
    fig.update_xaxes(title_text="Discount Band", showgrid=False)
    fig.update_yaxes(title_text="", showgrid=False)
    return fig


def build_payment_method_chart(df: pd.DataFrame) -> go.Figure:
    """Build interactive donut chart of revenue and AOV by payment method."""
    title = "Revenue Share by Payment Method"
    if df is None or df.empty:
        return build_empty_figure(title)

    total_rev = float(df["revenue"].sum())
    fig = go.Figure(
        data=[
            go.Pie(
                labels=df["payment_method"],
                values=df["revenue"],
                hole=0.58,
                marker=dict(colors=list(COLOR_PALETTE)),
                textinfo="label+percent",
                customdata=df[["orders", "avg_order_value", "profit"]],
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Revenue: $%{value:,.2f} (%{percent})<br>"
                    "Profit: $%{customdata[2]:,.2f}<br>"
                    "Orders: %{customdata[0]:,}<br>"
                    "AOV: $%{customdata[1]:,.2f}<extra></extra>"
                ),
            )
        ]
    )
    fig.update_layout(
        **BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=410,
        annotations=[
            dict(
                text=f"<b>${total_rev / 1_000_000:,.2f}M</b><br>Total"
                if total_rev >= 1_000_000
                else f"<b>${total_rev:,.0f}</b><br>Total",
                x=0.5,
                y=0.5,
                font=dict(size=14, color="#F8FAFC"),
                showarrow=False,
            )
        ],
    )
    return fig
