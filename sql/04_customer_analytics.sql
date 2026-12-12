-- =============================================================================
-- 04_customer_analytics.sql  |  Customer behaviour and value
-- NOT possible (no order dates): recency, RFM scoring, cohort retention,
-- customer acquisition trends. "Customer value" below is based on revenue of the
-- observed purchase and on an indicative annualisation of the STATED frequency.
-- =============================================================================

-- name: customer_segments
-- New / Returning / Loyal contribution (CTE + window share).
WITH seg AS (
    SELECT customer_segment,
           COUNT(*)                       AS customers,
           SUM(purchase_amount)           AS revenue,
           ROUND(AVG(purchase_amount), 2) AS aov,
           ROUND(AVG(previous_purchases), 2) AS avg_previous_purchases,
           ROUND(100.0 * AVG(is_subscriber), 2) AS subscriber_rate_pct
    FROM vw_purchase_enriched
    GROUP BY customer_segment
)
SELECT customer_segment, customers, revenue, aov, avg_previous_purchases, subscriber_rate_pct,
       ROUND(100.0 * customers / SUM(customers) OVER (), 2) AS customer_share_pct,
       ROUND(100.0 * revenue   / SUM(revenue)   OVER (), 2) AS revenue_share_pct
FROM seg
ORDER BY CASE customer_segment WHEN 'New' THEN 1 WHEN 'Returning' THEN 2 ELSE 3 END;

-- name: loyalty_bands
-- Order value by number of previous purchases.
SELECT CASE WHEN previous_purchases <= 1  THEN '1'
            WHEN previous_purchases <= 10 THEN '2-10'
            WHEN previous_purchases <= 25 THEN '11-25'
            WHEN previous_purchases <= 40 THEN '26-40'
            ELSE '41+' END AS previous_purchases_band,
       COUNT(*)                       AS customers,
       SUM(purchase_amount)           AS revenue,
       ROUND(AVG(purchase_amount), 2) AS aov,
       ROUND(100.0 * AVG(is_subscriber), 2) AS subscriber_rate_pct
FROM vw_purchase_enriched
GROUP BY 1
ORDER BY MIN(previous_purchases);

-- name: age_group_contribution
SELECT age_group,
       COUNT(*)                       AS customers,
       SUM(purchase_amount)           AS revenue,
       ROUND(AVG(purchase_amount), 2) AS aov,
       ROUND(100.0 * SUM(purchase_amount) / SUM(SUM(purchase_amount)) OVER (), 2) AS revenue_share_pct
FROM vw_purchase_enriched
GROUP BY age_group
ORDER BY revenue DESC;

-- name: gender_revenue
SELECT gender,
       COUNT(*) AS customers,
       SUM(purchase_amount) AS revenue,
       ROUND(AVG(purchase_amount), 2) AS aov
FROM vw_purchase_enriched
GROUP BY gender
ORDER BY revenue DESC;

-- name: subscription_comparison
-- Do subscribers spend more? Average spend and total revenue by subscription status.
SELECT subscription_status,
       COUNT(*)                       AS customers,
       ROUND(AVG(purchase_amount), 2) AS avg_spend,
       SUM(purchase_amount)           AS total_revenue,
       ROUND(AVG(previous_purchases), 2) AS avg_previous_purchases,
       ROUND(100.0 * AVG(is_discounted), 2) AS discount_rate_pct
FROM vw_purchase_enriched
GROUP BY subscription_status
ORDER BY subscription_status DESC;

-- name: subscription_by_segment
-- Subscriber penetration inside each lifecycle segment.
SELECT customer_segment,
       COUNT(*)                                          AS customers,
       SUM(is_subscriber)                                AS subscribers,
       ROUND(100.0 * AVG(is_subscriber), 2)              AS subscriber_rate_pct
FROM vw_purchase_enriched
GROUP BY customer_segment
ORDER BY MIN(previous_purchases);

-- name: purchase_frequency
-- Stated purchase frequency vs order value, ordered by interval length.
SELECT frequency_of_purchases,
       purchase_frequency_days,
       COUNT(*)                       AS customers,
       SUM(purchase_amount)           AS revenue,
       ROUND(AVG(purchase_amount), 2) AS aov
FROM vw_purchase_enriched
GROUP BY frequency_of_purchases, purchase_frequency_days
ORDER BY purchase_frequency_days, frequency_of_purchases;

-- name: customer_revenue_concentration
-- Revenue share of the top 10% / 20% / 50% of customers (cumulative window over a ranking).
WITH ranked AS (
    SELECT customer_id, purchase_amount,
           ROW_NUMBER() OVER (ORDER BY purchase_amount DESC, customer_id) AS rn,
           COUNT(*) OVER ()                                               AS n,
           SUM(purchase_amount) OVER ()                                   AS total
    FROM vw_purchase_enriched
)
SELECT p.top_customers_pct,
       ROUND(100.0 * SUM(r.purchase_amount) FILTER (WHERE r.rn <= FLOOR(r.n * p.top_customers_pct / 100.0))
                   / MAX(r.total), 2) AS revenue_share_pct
FROM ranked r
CROSS JOIN (VALUES (10), (20), (50)) AS p(top_customers_pct)
GROUP BY p.top_customers_pct
ORDER BY p.top_customers_pct;

-- name: customer_value_deciles
-- Deciles of INDICATIVE annual spend (assumption-based; see header). Ties broken by customer_id.
WITH ranked AS (
    SELECT customer_id, indicative_annual_spend,
           NTILE(10) OVER (ORDER BY indicative_annual_spend DESC, customer_id) AS decile
    FROM vw_purchase_enriched
)
SELECT decile,
       COUNT(*)                                                      AS customers,
       SUM(indicative_annual_spend)                                  AS indicative_annual_spend,
       ROUND(100.0 * SUM(indicative_annual_spend) / SUM(SUM(indicative_annual_spend)) OVER (), 2) AS share_pct
FROM ranked
GROUP BY decile
ORDER BY decile;

-- name: age_gender_matrix
-- Cross-tab of revenue by age group and gender (conditional aggregation).
SELECT age_group,
       SUM(purchase_amount) FILTER (WHERE gender = 'Female') AS female_revenue,
       SUM(purchase_amount) FILTER (WHERE gender = 'Male')   AS male_revenue,
       SUM(purchase_amount)                                  AS total_revenue
FROM vw_purchase_enriched
GROUP BY age_group
ORDER BY total_revenue DESC;
