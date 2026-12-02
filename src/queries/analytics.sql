-- ============================================================================
-- E-Commerce Sales & Business Intelligence SQL Reference Queries (PostgreSQL)
-- ============================================================================

-- 1. Executive KPI Summary
SELECT
    COALESCE(ROUND(SUM(revenue), 2), 0) AS total_revenue,
    COALESCE(ROUND(SUM(profit), 2), 0) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    COALESCE(ROUND(AVG(revenue), 2), 0) AS avg_order_value,
    COUNT(DISTINCT customer_id) AS total_customers,
    COALESCE(SUM(quantity), 0) AS total_units_sold
FROM ecommerce_orders;

-- 2. Monthly Revenue & Profit Trends with Month-over-Month Growth
WITH monthly AS (
    SELECT
        order_month,
        ROUND(SUM(revenue), 2) AS revenue,
        ROUND(SUM(profit), 2) AS profit,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM ecommerce_orders
    GROUP BY order_month
)
SELECT
    order_month,
    revenue,
    profit,
    orders,
    customers,
    ROUND(
        CASE WHEN LAG(revenue) OVER (ORDER BY order_month) > 0
             THEN ((revenue - LAG(revenue) OVER (ORDER BY order_month))
                   / LAG(revenue) OVER (ORDER BY order_month)) * 100.0
             ELSE 0
        END,
        2
    ) AS mom_growth_pct
FROM monthly
ORDER BY order_month;

-- 3. Sales & Profitability by Product Category
SELECT
    category,
    COUNT(DISTINCT order_id) AS orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue), 2) AS revenue,
    ROUND(SUM(profit), 2) AS profit,
    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2) AS profit_margin_pct,
    ROUND((SUM(revenue) / NULLIF(SUM(SUM(revenue)) OVER (), 0)) * 100.0, 2) AS revenue_share_pct
FROM ecommerce_orders
GROUP BY category
ORDER BY revenue DESC;

-- 4. Regional Sales & Margin Analysis
SELECT
    region,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(DISTINCT customer_id) AS customers,
    ROUND(SUM(revenue), 2) AS revenue,
    ROUND(SUM(profit), 2) AS profit,
    ROUND(AVG(revenue), 2) AS avg_order_value,
    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2) AS profit_margin_pct
FROM ecommerce_orders
GROUP BY region
ORDER BY revenue DESC;

-- 5. Top 10 Products by Revenue
SELECT
    product_id,
    product_name,
    category,
    COUNT(DISTINCT order_id) AS orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue), 2) AS revenue,
    ROUND(SUM(profit), 2) AS profit,
    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2) AS profit_margin_pct
FROM ecommerce_orders
GROUP BY product_id, product_name, category
ORDER BY revenue DESC
LIMIT 10;

-- 6. Customer RFM Segmentation
WITH reference AS (
    SELECT MAX(order_date) AS max_date FROM ecommerce_orders
),
customer_metrics AS (
    SELECT
        o.customer_id,
        (r.max_date - MAX(o.order_date)) AS recency_days,
        COUNT(DISTINCT o.order_id) AS frequency,
        ROUND(SUM(o.revenue), 2) AS monetary_revenue,
        ROUND(SUM(o.profit), 2) AS monetary_profit
    FROM ecommerce_orders o
    CROSS JOIN reference r
    GROUP BY o.customer_id, r.max_date
),
rfm_scores AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_revenue ASC) AS m_score
    FROM customer_metrics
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
        END AS customer_segment
    FROM rfm_scores
)
SELECT
    customer_segment,
    COUNT(*) AS customer_count,
    ROUND(SUM(monetary_revenue), 2) AS total_revenue,
    ROUND(SUM(monetary_profit), 2) AS total_profit,
    ROUND(AVG(monetary_revenue), 2) AS avg_customer_ltv,
    ROUND(AVG(frequency), 2) AS avg_orders_per_customer
FROM segmented
GROUP BY customer_segment
ORDER BY total_revenue DESC;

-- 7. Profit & Discount Impact Analysis
SELECT
    CASE
        WHEN discount_rate = 0 THEN '0% (Full Price)'
        WHEN discount_rate <= 0.10 THEN '1% - 10%'
        WHEN discount_rate <= 0.20 THEN '11% - 20%'
        ELSE '21%+'
    END AS discount_band,
    COUNT(DISTINCT order_id) AS orders,
    ROUND(SUM(revenue), 2) AS revenue,
    ROUND(SUM(profit), 2) AS profit,
    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100.0, 2) AS profit_margin_pct
FROM ecommerce_orders
GROUP BY discount_band
ORDER BY profit_margin_pct DESC;
