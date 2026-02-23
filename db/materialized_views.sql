DROP MATERIALIZED VIEW IF EXISTS mv_metrics CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mv_top_products CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mv_region_performance CASCADE;

-- Global metrics snapshot
CREATE MATERIALIZED VIEW mv_metrics AS
SELECT
    1 AS id,
    COUNT(DISTINCT order_id) AS total_orders,
    COALESCE(SUM(revenue), 0) AS total_revenue,
    COALESCE(SUM(profit), 0) AS total_profit,
    COALESCE(AVG(revenue), 0) AS avg_order_value,
    MIN(order_date) AS first_order_date,
    MAX(order_date) AS last_order_date
FROM core_sale;

CREATE UNIQUE INDEX mv_metrics_pkey ON mv_metrics (id);

-- Top products by revenue (top 100)
CREATE MATERIALIZED VIEW mv_top_products AS
SELECT rank, product_id, category, total_revenue, total_profit, total_quantity
FROM (
    SELECT
        ROW_NUMBER() OVER (ORDER BY total_revenue DESC)::int AS rank,
        product_id,
        category,
        total_revenue,
        total_profit,
        total_quantity
    FROM (
        SELECT
            product_id,
            category,
            SUM(revenue) AS total_revenue,
            SUM(profit) AS total_profit,
            SUM(quantity) AS total_quantity
        FROM core_sale
        GROUP BY product_id, category
    ) agg
) ranked
WHERE rank <= 100;

CREATE UNIQUE INDEX mv_top_products_pkey ON mv_top_products (rank, product_id);

-- Region performance aggregation
CREATE MATERIALIZED VIEW mv_region_performance AS
SELECT
    region,
    COUNT(DISTINCT order_id) AS total_orders,
    COALESCE(SUM(revenue), 0) AS total_revenue,
    COALESCE(SUM(profit), 0) AS total_profit,
    COALESCE(AVG(revenue), 0) AS avg_order_value
FROM core_sale
GROUP BY region;

CREATE UNIQUE INDEX mv_region_performance_pkey ON mv_region_performance (region);
