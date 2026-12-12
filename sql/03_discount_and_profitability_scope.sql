-- =============================================================================
-- 03_discount_and_profitability_scope.sql
--
-- PROFITABILITY LIMITATION: the dataset has NO cost, COGS, margin or expense
-- fields, so revenue cost analysis, gross profit and profit margin CANNOT be
-- calculated and are intentionally not estimated. It also does not say whether
-- `purchase_amount` is before or after the discount, so the revenue "given up"
-- by discounting is unknown.
-- What IS answerable is how discounts relate to order value, rating, product,
-- category and customer type - and which high-revenue products carry a quality
-- risk (rating below average). That is a proxy, not profitability.
-- =============================================================================

-- name: discount_overall
-- Discounted vs full-price orders.
SELECT discount_applied,
       COUNT(*)                                             AS orders,
       SUM(purchase_amount)                                 AS revenue,
       ROUND(AVG(purchase_amount), 2)                       AS aov,
       ROUND(AVG(review_rating), 2)                         AS avg_rating,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)   AS order_share_pct,
       ROUND(100.0 * SUM(purchase_amount) / SUM(SUM(purchase_amount)) OVER (), 2) AS revenue_share_pct
FROM vw_purchase_enriched
GROUP BY discount_applied
ORDER BY discount_applied DESC;

-- name: discount_by_category
-- AOV with vs without discount per category (FILTER aggregates) and the gap.
SELECT category,
       COUNT(*)                                                            AS orders,
       ROUND(100.0 * AVG(is_discounted), 2)                                AS discount_rate_pct,
       ROUND(AVG(purchase_amount) FILTER (WHERE discount_applied = 'Yes'), 2) AS aov_discounted,
       ROUND(AVG(purchase_amount) FILTER (WHERE discount_applied = 'No'), 2)  AS aov_full_price,
       ROUND(AVG(purchase_amount) FILTER (WHERE discount_applied = 'Yes')
           - AVG(purchase_amount) FILTER (WHERE discount_applied = 'No'), 2)  AS aov_diff
FROM vw_purchase_enriched
GROUP BY category
ORDER BY discount_rate_pct DESC;

-- name: discount_by_product
-- Discount dependency by product with a CASE band relative to the overall discount rate.
WITH p AS (
    SELECT item_purchased,
           COUNT(*)                                   AS orders,
           SUM(is_discounted)                         AS discounted_orders,
           ROUND(100.0 * AVG(is_discounted), 2)       AS discount_rate_pct,
           ROUND(AVG(purchase_amount) FILTER (WHERE discount_applied = 'Yes'), 2) AS aov_discounted,
           ROUND(AVG(purchase_amount) FILTER (WHERE discount_applied = 'No'), 2)  AS aov_full_price
    FROM vw_purchase_enriched
    GROUP BY item_purchased
)
SELECT item_purchased, orders, discounted_orders, discount_rate_pct, aov_discounted, aov_full_price,
       ROUND(aov_discounted - aov_full_price, 2) AS aov_diff,
       CASE WHEN discount_rate_pct >= (SELECT 100.0 * AVG(is_discounted) FROM vw_purchase_enriched) + 5
                 THEN 'Above overall rate (+5pp or more)'
            WHEN discount_rate_pct <= (SELECT 100.0 * AVG(is_discounted) FROM vw_purchase_enriched) - 5
                 THEN 'Below overall rate (-5pp or more)'
            ELSE 'Near overall rate' END AS discount_dependency,
       RANK() OVER (ORDER BY discount_rate_pct DESC) AS discount_rate_rank
FROM p
ORDER BY discount_rate_rank, item_purchased;

-- name: discount_by_segment
-- Discount rate and AOV by customer segment.
SELECT customer_segment,
       COUNT(*)                                                            AS orders,
       ROUND(100.0 * AVG(is_discounted), 2)                                AS discount_rate_pct,
       ROUND(AVG(purchase_amount) FILTER (WHERE discount_applied = 'Yes'), 2) AS aov_discounted,
       ROUND(AVG(purchase_amount) FILTER (WHERE discount_applied = 'No'), 2)  AS aov_full_price
FROM vw_purchase_enriched
GROUP BY customer_segment
ORDER BY MIN(previous_purchases);

-- name: subscription_discount_crosstab
-- Is the discount flag independent of subscription? (It is not: see output.)
SELECT subscription_status,
       COUNT(*) FILTER (WHERE discount_applied = 'No')  AS full_price_orders,
       COUNT(*) FILTER (WHERE discount_applied = 'Yes') AS discounted_orders,
       COUNT(*)                                         AS orders,
       ROUND(100.0 * AVG(is_discounted), 2)             AS discount_rate_pct
FROM vw_purchase_enriched
GROUP BY subscription_status
ORDER BY subscription_status DESC;

-- name: high_revenue_low_rating_products
-- QUALITY-RISK PROXY (not profit): products in the top 10 by revenue whose average
-- rating is below the overall average rating.
WITH product AS (
    SELECT item_purchased, category,
           SUM(purchase_amount)           AS revenue,
           ROUND(AVG(review_rating), 2)   AS avg_rating
    FROM vw_purchase_enriched
    GROUP BY item_purchased, category
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (ORDER BY revenue DESC, item_purchased) AS revenue_rank FROM product
)
SELECT item_purchased, category, revenue, revenue_rank, avg_rating,
       ROUND(avg_rating - (SELECT AVG(review_rating) FROM vw_purchase_enriched), 2) AS rating_vs_overall
FROM ranked
WHERE revenue_rank <= 10
  AND avg_rating < (SELECT AVG(review_rating) FROM vw_purchase_enriched)
ORDER BY revenue_rank;

-- name: rating_by_category_and_discount
-- Does the rating differ between discounted and full-price purchases?
SELECT category,
       ROUND(AVG(review_rating) FILTER (WHERE discount_applied = 'Yes'), 2) AS rating_discounted,
       ROUND(AVG(review_rating) FILTER (WHERE discount_applied = 'No'), 2)  AS rating_full_price,
       ROUND(AVG(review_rating), 2)                                         AS rating_all
FROM vw_purchase_enriched
GROUP BY category
ORDER BY category;
