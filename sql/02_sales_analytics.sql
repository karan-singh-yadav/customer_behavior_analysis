-- =============================================================================
-- 02_sales_analytics.sql  |  Sales performance
-- Unit: one row = one purchase by one distinct customer (orders == customers).
-- NOT possible with this dataset (no date column): monthly/quarterly/yearly
-- sales, MoM/YoY growth, running totals over time, and sales target vs actual.
-- "Running totals" below are cumulative over a ranking (Pareto), not over time.
-- Every query is tagged `-- name: <id>`; the runner saves results to
-- reports/sql_results/02_sales_analytics__<id>.csv
-- =============================================================================

-- name: kpi_overview
-- Headline KPIs: revenue, orders, AOV, spread of order value, rating.
SELECT COUNT(*)                                        AS orders,
       COUNT(DISTINCT customer_id)                     AS customers,
       SUM(purchase_amount)                            AS total_revenue,
       ROUND(AVG(purchase_amount), 2)                  AS aov,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY purchase_amount) AS median_order_value,
       MIN(purchase_amount)                            AS min_order_value,
       MAX(purchase_amount)                            AS max_order_value,
       ROUND(AVG(review_rating), 2)                    AS avg_review_rating,
       ROUND(100.0 * AVG(is_discounted), 2)            AS discount_rate_pct,
       ROUND(100.0 * AVG(is_subscriber), 2)            AS subscriber_rate_pct
FROM vw_purchase_enriched;

-- name: revenue_by_category
-- Category performance with share of total (window over the grouped result), rank, and
-- revenue per product (category totals largely follow how many products a category has).
SELECT category,
       COUNT(DISTINCT item_purchased)                       AS products,
       COUNT(*)                                             AS orders,
       SUM(purchase_amount)                                 AS revenue,
       ROUND(SUM(purchase_amount)::numeric / COUNT(DISTINCT item_purchased), 2) AS revenue_per_product,
       ROUND(AVG(purchase_amount), 2)                       AS aov,
       ROUND(100.0 * SUM(purchase_amount) / SUM(SUM(purchase_amount)) OVER (), 2) AS revenue_share_pct,
       RANK() OVER (ORDER BY SUM(purchase_amount) DESC)     AS revenue_rank
FROM vw_purchase_enriched
GROUP BY category
ORDER BY revenue DESC;

-- name: product_performance_pareto
-- All products ranked by revenue with a RUNNING TOTAL of revenue share (Pareto).
-- Ties on revenue are broken alphabetically so the ranking is deterministic.
WITH product AS (
    SELECT item_purchased,
           category,
           COUNT(*)                       AS orders,
           SUM(purchase_amount)           AS revenue,
           ROUND(AVG(purchase_amount), 2) AS aov
    FROM vw_purchase_enriched
    GROUP BY item_purchased, category
)
SELECT ROW_NUMBER() OVER (ORDER BY revenue DESC, item_purchased) AS revenue_rank,
       item_purchased,
       category,
       orders,
       revenue,
       aov,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2) AS revenue_share_pct,
       ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC, item_purchased
                                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                   / SUM(revenue) OVER (), 2)           AS cumulative_revenue_share_pct
FROM product
ORDER BY revenue_rank;

-- name: top_10_products
-- Top 10 products by revenue (CTE + ranking window).
WITH product AS (
    SELECT item_purchased, COUNT(*) AS orders, SUM(purchase_amount) AS revenue,
           ROUND(AVG(purchase_amount), 2) AS aov
    FROM vw_purchase_enriched
    GROUP BY item_purchased
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (ORDER BY revenue DESC, item_purchased) AS rn FROM product
)
SELECT rn AS rank, item_purchased, orders, revenue, aov
FROM ranked WHERE rn <= 10 ORDER BY rn;

-- name: bottom_10_products
-- Bottom 10 products by revenue.
WITH product AS (
    SELECT item_purchased, COUNT(*) AS orders, SUM(purchase_amount) AS revenue,
           ROUND(AVG(purchase_amount), 2) AS aov
    FROM vw_purchase_enriched
    GROUP BY item_purchased
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (ORDER BY revenue ASC, item_purchased) AS rn FROM product
)
SELECT rn AS rank_from_bottom, item_purchased, orders, revenue, aov
FROM ranked WHERE rn <= 10 ORDER BY rn;

-- name: top_3_products_per_category
-- Top 3 most purchased products inside each category (partitioned ranking).
WITH item_counts AS (
    SELECT category, item_purchased, COUNT(*) AS orders, SUM(purchase_amount) AS revenue
    FROM vw_purchase_enriched
    GROUP BY category, item_purchased
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY orders DESC, item_purchased) AS rank_in_category
    FROM item_counts
)
SELECT category, item_purchased, orders, revenue, rank_in_category
FROM ranked WHERE rank_in_category <= 3
ORDER BY category, rank_in_category;

-- name: revenue_by_region
-- Region totals AND per-state normalisation (a region's total mostly reflects its state count).
SELECT region,
       COUNT(DISTINCT location)                              AS states,
       COUNT(*)                                              AS orders,
       SUM(purchase_amount)                                  AS revenue,
       ROUND(AVG(purchase_amount), 2)                        AS aov,
       ROUND(100.0 * SUM(purchase_amount) / SUM(SUM(purchase_amount)) OVER (), 2) AS revenue_share_pct,
       ROUND(SUM(purchase_amount)::numeric / COUNT(DISTINCT location), 2) AS revenue_per_state
FROM vw_purchase_enriched
GROUP BY region
ORDER BY revenue DESC;

-- name: revenue_by_state_ranked
-- State ranking with NTILE quartile and a CASE flag versus the average state (subquery).
SELECT location AS state,
       region,
       COUNT(*)                       AS orders,
       SUM(purchase_amount)           AS revenue,
       ROUND(AVG(purchase_amount), 2) AS aov,
       RANK() OVER (ORDER BY SUM(purchase_amount) DESC)   AS revenue_rank,
       NTILE(4) OVER (ORDER BY SUM(purchase_amount) DESC, location) AS revenue_quartile,
       CASE WHEN SUM(purchase_amount) >=
                 (SELECT AVG(s.rev) FROM (SELECT SUM(purchase_amount) AS rev
                                          FROM vw_purchase_enriched GROUP BY location) s)
            THEN 'At/above average state' ELSE 'Below average state' END AS vs_average_state
FROM vw_purchase_enriched
GROUP BY location, region
ORDER BY revenue_rank, state;

-- name: region_category_mix
-- Category share inside each region (partitioned window; shows mix differences).
WITH rc AS (
    SELECT region, category, SUM(purchase_amount) AS revenue
    FROM vw_purchase_enriched GROUP BY region, category
)
SELECT region, category, revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (PARTITION BY region), 2) AS pct_of_region_revenue
FROM rc ORDER BY region, revenue DESC;

-- name: revenue_by_season
-- Seasonal revenue and AOV (the only calendar-like field in the data).
SELECT season,
       COUNT(*)                       AS orders,
       SUM(purchase_amount)           AS revenue,
       ROUND(AVG(purchase_amount), 2) AS aov,
       ROUND(100.0 * SUM(purchase_amount) / SUM(SUM(purchase_amount)) OVER (), 2) AS revenue_share_pct
FROM vw_purchase_enriched
GROUP BY season
ORDER BY revenue DESC;

-- name: order_value_bands
-- Order-volume analysis: how many orders and how much revenue per order-value band.
SELECT spend_band,
       COUNT(*)                                             AS orders,
       SUM(purchase_amount)                                 AS revenue,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)   AS order_share_pct,
       ROUND(100.0 * SUM(purchase_amount) / SUM(SUM(purchase_amount)) OVER (), 2) AS revenue_share_pct
FROM vw_purchase_enriched
GROUP BY spend_band
ORDER BY MIN(purchase_amount);

-- name: aov_index_by_category
-- AOV index vs overall AOV (100 = company average); scalar subquery for the benchmark.
SELECT category,
       ROUND(AVG(purchase_amount), 2) AS aov,
       ROUND(100.0 * AVG(purchase_amount) /
             (SELECT AVG(purchase_amount) FROM vw_purchase_enriched), 1) AS aov_index
FROM vw_purchase_enriched
GROUP BY category
ORDER BY aov_index DESC;

-- name: shipping_and_payment
-- Revenue by shipping type and payment method in one result (UNION ALL).
SELECT 'shipping_type' AS dimension, shipping_type AS member, COUNT(*) AS orders,
       SUM(purchase_amount) AS revenue, ROUND(AVG(purchase_amount), 2) AS aov
FROM vw_purchase_enriched GROUP BY shipping_type
UNION ALL
SELECT 'payment_method', payment_method, COUNT(*), SUM(purchase_amount), ROUND(AVG(purchase_amount), 2)
FROM vw_purchase_enriched GROUP BY payment_method
ORDER BY dimension, revenue DESC;
