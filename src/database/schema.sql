-- PostgreSQL Schema for E-Commerce Sales & Business Intelligence Dashboard

CREATE TABLE IF NOT EXISTS ecommerce_orders (
    order_id          VARCHAR(32) PRIMARY KEY,
    order_date        DATE NOT NULL,
    customer_id       VARCHAR(32) NOT NULL,
    product_id        VARCHAR(32) NOT NULL,
    product_name      VARCHAR(180) NOT NULL,
    category          VARCHAR(80) NOT NULL,
    sub_category      VARCHAR(80) NOT NULL,
    region            VARCHAR(80) NOT NULL,
    payment_method    VARCHAR(64) NOT NULL,
    quantity          INTEGER NOT NULL CHECK (quantity > 0),
    unit_price        NUMERIC(12, 2) NOT NULL CHECK (unit_price > 0),
    unit_cost         NUMERIC(12, 2) NOT NULL CHECK (unit_cost > 0),
    discount_rate     NUMERIC(5, 4) NOT NULL CHECK (discount_rate >= 0 AND discount_rate <= 0.60),
    gross_sales       NUMERIC(14, 2) NOT NULL CHECK (gross_sales >= 0),
    discount_amount   NUMERIC(14, 2) NOT NULL CHECK (discount_amount >= 0),
    revenue           NUMERIC(14, 2) NOT NULL CHECK (revenue >= 0),
    total_cost        NUMERIC(14, 2) NOT NULL CHECK (total_cost >= 0),
    profit            NUMERIC(14, 2) NOT NULL,
    profit_margin_pct NUMERIC(7, 2) NOT NULL,
    order_year        INTEGER NOT NULL,
    order_month       VARCHAR(7) NOT NULL,
    order_quarter     VARCHAR(8) NOT NULL,
    loaded_at         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_orders_order_date ON ecommerce_orders (order_date);
CREATE INDEX IF NOT EXISTS idx_orders_order_month ON ecommerce_orders (order_month);
CREATE INDEX IF NOT EXISTS idx_orders_region ON ecommerce_orders (region);
CREATE INDEX IF NOT EXISTS idx_orders_category ON ecommerce_orders (category);
CREATE INDEX IF NOT EXISTS idx_orders_payment ON ecommerce_orders (payment_method);
CREATE INDEX IF NOT EXISTS idx_orders_customer ON ecommerce_orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_product ON ecommerce_orders (product_id);

CREATE OR REPLACE VIEW vw_monthly_performance AS
SELECT
    order_month,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS unique_customers,
    SUM(quantity) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(AVG(revenue), 2) AS avg_order_value,
    ROUND(
        CASE WHEN SUM(revenue) > 0
             THEN (SUM(profit) / SUM(revenue)) * 100.0
             ELSE 0
        END,
        2
    ) AS profit_margin_pct
FROM ecommerce_orders
GROUP BY order_month
ORDER BY order_month;
