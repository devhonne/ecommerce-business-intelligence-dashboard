"""Tests for PostgreSQL database layer, schema, repository, and SQL analytics service."""

from __future__ import annotations

from datetime import date
import os
from unittest.mock import MagicMock

import pandas as pd
import pytest

from config.settings import DatabaseConfig, get_config
from src.data.cleaner import DataCleaner
from src.data.generator import generate_sample_dataset
from src.database.connection import DatabaseManager
from src.database.repository import SCHEMA_SQL_PATH, EcommerceRepository
from src.exceptions import DatabaseConnectionError, QueryExecutionError
from src.queries.analytics_queries import AnalyticsQueryService, DashboardFilters


def _default_filters() -> DashboardFilters:
    return DashboardFilters(
        start_date=date(2024, 1, 1),
        end_date=date(2025, 12, 31),
        regions=("North America", "Europe"),
        categories=("Electronics", "Fashion"),
        payment_methods=("Credit Card", "PayPal"),
    )


def test_schema_sql_contains_expected_table_and_indexes() -> None:
    ddl = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS ecommerce_orders" in ddl
    assert "CREATE INDEX IF NOT EXISTS idx_orders_order_date" in ddl
    assert "CREATE OR REPLACE VIEW vw_monthly_performance" in ddl


def test_build_where_clause_parameterizes_all_filters() -> None:
    filters = _default_filters()
    where_sql, params, expanding = AnalyticsQueryService._build_where_clause(filters)

    assert "order_date BETWEEN :start_date AND :end_date" in where_sql
    assert "region IN :regions" in where_sql
    assert "category IN :categories" in where_sql
    assert "payment_method IN :payment_methods" in where_sql
    assert params["start_date"] == date(2024, 1, 1)
    assert params["regions"] == ["North America", "Europe"]
    assert len(expanding) == 3


def test_empty_dimension_short_circuits_queries_safely() -> None:
    mock_engine = MagicMock()
    service = AnalyticsQueryService(mock_engine)
    empty_filters = DashboardFilters(
        start_date=date(2024, 1, 1),
        end_date=date(2025, 12, 31),
        regions=(),
        categories=("Electronics",),
        payment_methods=("Credit Card",),
    )

    kpis = service.get_kpi_summary(empty_filters)
    assert kpis["total_revenue"] == 0.0
    assert kpis["total_orders"] == 0
    assert service.get_monthly_revenue_trend(empty_filters).empty
    mock_engine.connect.assert_not_called()


def test_database_config_normalizes_cloud_urls_and_sslmode() -> None:
    cfg_url = DatabaseConfig(
        host="unused",
        port=5432,
        database="unused",
        user="unused",
        password="unused",
        database_url="postgres://user:pass@cloud-db.example.com:5432/ecommerce_analytics",
        sslmode="require",
    )
    assert cfg_url.sqlalchemy_url == (
        "postgresql+psycopg2://user:pass@cloud-db.example.com:5432/ecommerce_analytics?sslmode=require"
    )

    cfg_parts = DatabaseConfig(
        host="cloud-db.example.com",
        port=5432,
        database="ecommerce_analytics",
        user="user",
        password="p@ss",
        sslmode="require",
    )
    assert cfg_parts.sqlalchemy_url == (
        "postgresql+psycopg2://user:p%40ss@cloud-db.example.com:5432/ecommerce_analytics?sslmode=require"
    )


def test_database_manager_raises_clear_error_on_unreachable_host() -> None:
    bad_cfg = DatabaseConfig(
        host="127.0.0.1",
        port=59999,
        database="nonexistent_db",
        user="postgres",
        password="bad",
    )
    manager = DatabaseManager(bad_cfg)
    with pytest.raises(DatabaseConnectionError):
        manager.verify_connection()
    manager.dispose()


def test_query_service_wraps_sqlalchemy_errors() -> None:
    from sqlalchemy.exc import SQLAlchemyError

    mock_engine = MagicMock()
    mock_engine.connect.side_effect = SQLAlchemyError("simulated failure")
    service = AnalyticsQueryService(mock_engine)

    with pytest.raises(QueryExecutionError):
        service.get_monthly_revenue_trend(_default_filters())


def _postgres_credentials_configured() -> bool:
    cfg = get_config()
    has_real_password = bool(cfg.db.password) and cfg.db.password != "your_password_here"
    return bool(has_real_password or cfg.db.database_url or os.getenv("RUN_LIVE_PG_TESTS"))


@pytest.mark.skipif(
    not _postgres_credentials_configured(),
    reason="PostgreSQL credentials not configured in .env (set PGPASSWORD or DATABASE_URL).",
)
def test_live_postgres_etl_and_sql_analytics() -> None:
    cfg = get_config()
    manager = DatabaseManager(cfg.db)
    restore_df: pd.DataFrame | None = None
    if cfg.clean_data_path.exists():
        restore_df = pd.read_csv(cfg.clean_data_path, parse_dates=["order_date"])
        restore_df["order_date"] = restore_df["order_date"].dt.date

    try:
        manager.ensure_database_exists()
        ok, version = manager.verify_connection()
        assert ok and "PostgreSQL" in version

        repo = EcommerceRepository(manager)
        repo.initialize_schema()

        raw_df = generate_sample_dataset(n_rows=250, seed=11, inject_anomalies=True)
        clean_df, _ = DataCleaner().clean(raw_df)
        loaded = repo.load_orders(clean_df, replace_existing=True)

        assert loaded == len(clean_df)
        assert repo.get_order_count() == len(clean_df)

        meta = repo.get_filter_metadata()
        filters = DashboardFilters(
            start_date=meta.min_date,
            end_date=meta.max_date,
            regions=tuple(meta.regions),
            categories=tuple(meta.categories),
            payment_methods=tuple(meta.payment_methods),
        )

        service = AnalyticsQueryService(manager.engine)
        kpis = service.get_kpi_summary(filters)
        assert kpis["total_orders"] == len(clean_df)
        assert kpis["total_revenue"] > 0
        assert kpis["total_customers"] > 0

        assert not service.get_monthly_revenue_trend(filters).empty
        assert not service.get_sales_by_category(filters).empty
        assert not service.get_regional_sales_analysis(filters).empty
        assert len(service.get_top_10_products(filters)) == 10
        assert not service.get_customer_segmentation(filters).empty
        assert not service.get_profit_analysis(filters).empty
        assert not service.get_payment_method_breakdown(filters).empty
    finally:
        if restore_df is not None and not restore_df.empty:
            EcommerceRepository(manager).load_orders(restore_df, replace_existing=True)
        manager.dispose()
