-- =============================================================================
-- 01_views.sql  |  Reusable enriched view used by every analytics script
-- Derives segment / band columns in SQL (independent of the Python features, so
-- the two implementations can be reconciled - see behaviopredict/reconcile.py).
-- =============================================================================
CREATE OR REPLACE VIEW vw_purchase_enriched AS
SELECT
    c.*,
    g.region,
    g.division,
    -- Lifecycle segment (same rule as the original Q7; <=1 guards against a 0 value)
    CASE
        WHEN c.previous_purchases <= 1              THEN 'New'
        WHEN c.previous_purchases BETWEEN 2 AND 10  THEN 'Returning'
        ELSE 'Loyal'
    END AS customer_segment,
    CASE
        WHEN c.purchase_amount <= 40 THEN 'Low (<=40)'
        WHEN c.purchase_amount <= 70 THEN 'Medium (41-70)'
        ELSE 'High (>70)'
    END AS spend_band,
    CASE
        WHEN c.review_rating < 3.5 THEN 'Low (<3.5)'
        WHEN c.review_rating < 4.5 THEN 'Medium (3.5-4.4)'
        ELSE 'High (>=4.5)'
    END AS rating_band,
    (c.discount_applied = 'Yes')::int       AS is_discounted,
    (c.subscription_status = 'Yes')::int    AS is_subscriber,
    -- ASSUMPTION-BASED, indicative only: observed ticket repeated at the stated frequency
    ROUND(c.purchase_amount * 365.0 / c.purchase_frequency_days, 2) AS indicative_annual_spend
FROM customer c
JOIN dim_geography g ON g.state = c.location;
