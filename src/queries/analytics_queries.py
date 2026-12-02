"""Parameterized PostgreSQL analytics query execution service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import pandas as pd
from sqlalchemy import bindparam, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.exceptions import QueryExecutionError
from src.logging_config import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class DashboardFilters:
    """Active user filter selections applied across all BI queries."""

    start_date: date
    end_date: date
    regions: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    payment_methods: tuple[str, ...] = ()

    @property
    def has_empty_dimension(self) -> bool:
        """Return True if any multi-select dimension was explicitly cleared to empty."""
        return (
            len(self.regions) == 0
            or len(self.categories) == 0
            or len(self.payment_methods) == 0
        )


class AnalyticsQueryService:
    """Executes parameterized PostgreSQL analytical queries for the BI dashboard."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    @staticmethod
    def _build_where_clause(
        filters: DashboardFilters, alias: str = ""
    ) -> tuple[str, dict[str, Any], list[Any]]:
        prefix = f"{alias}." if alias else ""
        clauses = [f"{prefix}order_date BETWEEN :start_date AND :end_date"]
        params: dict[str, Any] = {
            "start_date": filters.start_date,
            "end_date": filters.end_date,
        }
        expanding_params: list[Any] = []

        if filters.regions:
            clauses.append(f"{prefix}region IN :regions")
            params["regions"] = list(filters.regions)
            expanding_params.append(bindparam("regions", expanding=True))

        if filters.categories:
            clauses.append(f"{prefix}category IN :categories")
            params["categories"] = list(filters.categories)
            expanding_params.append(bindparam("categories", expanding=True))

        if filters.payment_methods:
            clauses.append(f"{prefix}payment_method IN :payment_methods")
            params["payment_methods"] = list(filters.payment_methods)
            expanding_params.append(bindparam("payment_methods", expanding=True))

        return " AND ".join(clauses), params, expanding_params

    def _run_df_query(self, sql: str, filters: DashboardFilters, alias: str = "") -> pd.DataFrame:
        if filters.has_empty_dimension:
            return pd.DataFrame()

        where_sql, params, expanding = self._build_where_clause(filters, alias=alias)
        formatted_sql = sql.format(where_clause=where_sql)
        stmt = text(formatted_sql)
        if expanding:
            stmt = stmt.bindparams(*expanding)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(stmt, params)
                rows = result.mappings().all()
            return pd.DataFrame(rows)
        except SQLAlchemyError as exc:
            logger.error("SQL query execution failed: %s", exc)
            raise QueryExecutionError(f"Failed to execute analytics query: {exc}") from exc

    def get_kpi_summary(self, filters: DashboardFilters) -> dict[str, float | int]:
        """Compute core executive KPIs for the selected filter slice."""
        if filters.has_empty_dimension:
            return {
                "total_revenue": 0.0,
                "total_profit": 0.0,
                "profit_margin_pct": 0.0,
                "total_orders": 0,
                "avg_order_value": 0.0,
                "total_customers": 0,
                "total_units_sold": 0,
            }

        sql = """
            SELECT
                COALESCE(ROUND(SUM(revenue), 2), 0.0) AS total_revenue,
                COALESCE(ROUND(SUM(profit), 2), 0.0) AS total_profit,
                COALESCE(
                    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2),
                    0.0
                ) AS profit_margin_pct,
                COUNT(DISTINCT order_id) AS total_orders,
                COALESCE(ROUND(AVG(revenue), 2), 0.0) AS avg_order_value,
                COUNT(DISTINCT customer_id) AS total_customers,
                COALESCE(SUM(quantity), 0) AS total_units_sold
            FROM ecommerce_orders
            WHERE {where_clause}
        """
        df = self._run_df_query(sql, filters)
        if df.empty:
            return {
                "total_revenue": 0.0,
                "total_profit": 0.0,
                "profit_margin_pct": 0.0,
                "total_orders": 0,
                "avg_order_value": 0.0,
                "total_customers": 0,
                "total_units_sold": 0,
            }
        row = df.iloc[0]
        return {
            "total_revenue": float(row["total_revenue"]),
            "total_profit": float(row["total_profit"]),
            "profit_margin_pct": float(row["profit_margin_pct"]),
            "total_orders": int(row["total_orders"]),
            "avg_order_value": float(row["avg_order_value"]),
            "total_customers": int(row["total_customers"]),
            "total_units_sold": int(row["total_units_sold"]),
        }

    def get_monthly_revenue_trend(self, filters: DashboardFilters) -> pd.DataFrame:
        """Fetch monthly revenue, profit, orders, and MoM growth rate."""
        sql = """
            WITH monthly AS (
                SELECT
                    order_month,
                    ROUND(SUM(revenue), 2) AS revenue,
                    ROUND(SUM(profit), 2) AS profit,
                    COUNT(DISTINCT order_id) AS orders,
                    COUNT(DISTINCT customer_id) AS customers,
                    ROUND(AVG(revenue), 2) AS avg_order_value
                FROM ecommerce_orders
                WHERE {where_clause}
                GROUP BY order_month
            )
            SELECT
                order_month,
                CAST(revenue AS DOUBLE PRECISION) AS revenue,
                CAST(profit AS DOUBLE PRECISION) AS profit,
                orders,
                customers,
                CAST(avg_order_value AS DOUBLE PRECISION) AS avg_order_value,
                CAST(
                    ROUND(
                        CASE WHEN LAG(revenue) OVER (ORDER BY order_month) > 0
                             THEN ((revenue - LAG(revenue) OVER (ORDER BY order_month))
                                   / LAG(revenue) OVER (ORDER BY order_month)) * 100.0
                             ELSE 0.0
                        END,
                        2
                    ) AS DOUBLE PRECISION
                ) AS mom_growth_pct
            FROM monthly
            ORDER BY order_month
        """
        return self._run_df_query(sql, filters)

    def get_sales_by_category(self, filters: DashboardFilters) -> pd.DataFrame:
        """Fetch revenue, profit, units sold, and share by product category."""
        sql = """
            SELECT
                category,
                COUNT(DISTINCT order_id) AS orders,
                SUM(quantity) AS units_sold,
                CAST(ROUND(SUM(revenue), 2) AS DOUBLE PRECISION) AS revenue,
                CAST(ROUND(SUM(profit), 2) AS DOUBLE PRECISION) AS profit,
                CAST(
                    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS profit_margin_pct,
                CAST(
                    ROUND((SUM(revenue) / NULLIF(SUM(SUM(revenue)) OVER (), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS revenue_share_pct
            FROM ecommerce_orders
            WHERE {where_clause}
            GROUP BY category
            ORDER BY revenue DESC
        """
        return self._run_df_query(sql, filters)

    def get_sales_by_subcategory(self, filters: DashboardFilters) -> pd.DataFrame:
        """Fetch category and sub-category hierarchy breakdown for treemap/drilldown."""
        sql = """
            SELECT
                category,
                sub_category,
                COUNT(DISTINCT order_id) AS orders,
                CAST(ROUND(SUM(revenue), 2) AS DOUBLE PRECISION) AS revenue,
                CAST(ROUND(SUM(profit), 2) AS DOUBLE PRECISION) AS profit,
                CAST(
                    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS profit_margin_pct
            FROM ecommerce_orders
            WHERE {where_clause}
            GROUP BY category, sub_category
            ORDER BY revenue DESC
        """
        return self._run_df_query(sql, filters)

    def get_regional_sales_analysis(self, filters: DashboardFilters) -> pd.DataFrame:
        """Fetch regional revenue, profit, customer count, AOV, and margin."""
        sql = """
            SELECT
                region,
                COUNT(DISTINCT order_id) AS orders,
                COUNT(DISTINCT customer_id) AS customers,
                CAST(ROUND(SUM(revenue), 2) AS DOUBLE PRECISION) AS revenue,
                CAST(ROUND(SUM(profit), 2) AS DOUBLE PRECISION) AS profit,
                CAST(ROUND(AVG(revenue), 2) AS DOUBLE PRECISION) AS avg_order_value,
                CAST(
                    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS profit_margin_pct,
                CAST(
                    ROUND((SUM(revenue) / NULLIF(SUM(SUM(revenue)) OVER (), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS revenue_share_pct
            FROM ecommerce_orders
            WHERE {where_clause}
            GROUP BY region
            ORDER BY revenue DESC
        """
        return self._run_df_query(sql, filters)

    def get_top_10_products(
        self, filters: DashboardFilters, sort_by: str = "revenue"
    ) -> pd.DataFrame:
        """Fetch top 10 products ranked by revenue or profit."""
        order_col = "profit" if sort_by == "profit" else "revenue"
        sql = f"""
            SELECT
                product_id,
                product_name,
                category,
                COUNT(DISTINCT order_id) AS orders,
                SUM(quantity) AS units_sold,
                CAST(ROUND(SUM(revenue), 2) AS DOUBLE PRECISION) AS revenue,
                CAST(ROUND(SUM(profit), 2) AS DOUBLE PRECISION) AS profit,
                CAST(
                    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS profit_margin_pct,
                CAST(ROUND(AVG(discount_rate) * 100.0, 2) AS DOUBLE PRECISION) AS avg_discount_pct
            FROM ecommerce_orders
            WHERE {{where_clause}}
            GROUP BY product_id, product_name, category
            ORDER BY {order_col} DESC
            LIMIT 10
        """
        return self._run_df_query(sql, filters)

    def get_customer_segmentation(self, filters: DashboardFilters) -> pd.DataFrame:
        """Compute SQL RFM customer segmentation and aggregate business impact."""
        sql = """
            WITH filtered AS (
                SELECT *
                FROM ecommerce_orders
                WHERE {where_clause}
            ),
            ref_date AS (
                SELECT MAX(order_date) AS max_date FROM filtered
            ),
            customer_rfm AS (
                SELECT
                    f.customer_id,
                    (r.max_date - MAX(f.order_date)) AS recency_days,
                    COUNT(DISTINCT f.order_id) AS frequency,
                    SUM(f.revenue) AS monetary_revenue,
                    SUM(f.profit) AS monetary_profit
                FROM filtered f
                CROSS JOIN ref_date r
                GROUP BY f.customer_id, r.max_date
            ),
            scored AS (
                SELECT
                    *,
                    NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
                    NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
                    NTILE(4) OVER (ORDER BY monetary_revenue ASC) AS m_score
                FROM customer_rfm
            ),
            segmented AS (
                SELECT
                    *,
                    CASE
                        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
                        WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
                        WHEN r_score >= 3 AND (f_score + m_score) >= 3 THEN 'Potential Loyalists'
                        WHEN r_score <= 2 AND m_score >= 3 THEN 'At Risk High-Value'
                        ELSE 'Needs Attention'
                    END AS segment
                FROM scored
            )
            SELECT
                segment,
                COUNT(*) AS customer_count,
                CAST(ROUND(SUM(monetary_revenue), 2) AS DOUBLE PRECISION) AS total_revenue,
                CAST(ROUND(SUM(monetary_profit), 2) AS DOUBLE PRECISION) AS total_profit,
                CAST(ROUND(AVG(monetary_revenue), 2) AS DOUBLE PRECISION) AS avg_customer_ltv,
                CAST(ROUND(AVG(frequency), 2) AS DOUBLE PRECISION) AS avg_orders_per_customer,
                CAST(ROUND(AVG(recency_days), 1) AS DOUBLE PRECISION) AS avg_recency_days,
                CAST(
                    ROUND((SUM(monetary_revenue) / NULLIF(SUM(SUM(monetary_revenue)) OVER (), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS revenue_share_pct
            FROM segmented
            GROUP BY segment
            ORDER BY total_revenue DESC
        """
        return self._run_df_query(sql, filters)

    def get_profit_analysis(self, filters: DashboardFilters) -> pd.DataFrame:
        """Analyze profit margin and revenue across discount bands and categories."""
        sql = """
            SELECT
                category,
                CASE
                    WHEN discount_rate = 0 THEN '0% (Full Price)'
                    WHEN discount_rate <= 0.10 THEN '1% - 10%'
                    WHEN discount_rate <= 0.20 THEN '11% - 20%'
                    ELSE '21%+'
                END AS discount_band,
                COUNT(DISTINCT order_id) AS orders,
                CAST(ROUND(SUM(revenue), 2) AS DOUBLE PRECISION) AS revenue,
                CAST(ROUND(SUM(total_cost), 2) AS DOUBLE PRECISION) AS total_cost,
                CAST(ROUND(SUM(profit), 2) AS DOUBLE PRECISION) AS profit,
                CAST(
                    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2)
                    AS DOUBLE PRECISION
                ) AS profit_margin_pct
            FROM ecommerce_orders
            WHERE {where_clause}
            GROUP BY category, discount_band
            ORDER BY category, discount_band
        """
        return self._run_df_query(sql, filters)

    def get_payment_method_breakdown(self, filters: DashboardFilters) -> pd.DataFrame:
        """Fetch order volume, revenue, and AOV by payment method."""
        sql = """
            SELECT
                payment_method,
                COUNT(DISTINCT order_id) AS orders,
                CAST(ROUND(SUM(revenue), 2) AS DOUBLE PRECISION) AS revenue,
                CAST(ROUND(SUM(profit), 2) AS DOUBLE PRECISION) AS profit,
                CAST(ROUND(AVG(revenue), 2) AS DOUBLE PRECISION) AS avg_order_value
            FROM ecommerce_orders
            WHERE {where_clause}
            GROUP BY payment_method
            ORDER BY revenue DESC
        """
        return self._run_df_query(sql, filters)

    def get_filtered_orders(self, filters: DashboardFilters, limit: int = 500) -> pd.DataFrame:
        """Fetch filtered order-level records for inspection and CSV export."""
        safe_limit = max(1, min(int(limit), 10000))
        sql = f"""
            SELECT
                order_id,
                order_date,
                customer_id,
                product_name,
                category,
                sub_category,
                region,
                payment_method,
                quantity,
                CAST(unit_price AS DOUBLE PRECISION) AS unit_price,
                CAST(discount_rate AS DOUBLE PRECISION) AS discount_rate,
                CAST(revenue AS DOUBLE PRECISION) AS revenue,
                CAST(profit AS DOUBLE PRECISION) AS profit,
                CAST(profit_margin_pct AS DOUBLE PRECISION) AS profit_margin_pct
            FROM ecommerce_orders
            WHERE {{where_clause}}
            ORDER BY order_date DESC, order_id DESC
            LIMIT {safe_limit}
        """
        return self._run_df_query(sql, filters)
