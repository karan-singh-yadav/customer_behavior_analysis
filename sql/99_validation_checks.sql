-- =============================================================================
-- 99_validation_checks.sql  |  Integrity checks. Each returns (check_name, passed).
-- The runner fails the pipeline if any `passed` is false.
-- =============================================================================

-- name: chk_row_count_positive
SELECT 'row_count_positive' AS check_name, COUNT(*) > 0 AS passed FROM customer;

-- name: chk_customer_id_unique
SELECT 'customer_id_unique' AS check_name, COUNT(*) = COUNT(DISTINCT customer_id) AS passed FROM customer;

-- name: chk_category_totals_equal_grand_total
SELECT 'category_revenue_sums_to_total' AS check_name,
       (SELECT SUM(r) FROM (SELECT SUM(purchase_amount) AS r FROM vw_purchase_enriched GROUP BY category) x)
     = (SELECT SUM(purchase_amount) FROM customer) AS passed;

-- name: chk_region_totals_equal_grand_total
SELECT 'region_revenue_sums_to_total' AS check_name,
       (SELECT SUM(r) FROM (SELECT SUM(purchase_amount) AS r FROM vw_purchase_enriched GROUP BY region) x)
     = (SELECT SUM(purchase_amount) FROM customer) AS passed;

-- name: chk_view_does_not_drop_rows
SELECT 'enriched_view_row_count_matches_fact' AS check_name,
       (SELECT COUNT(*) FROM vw_purchase_enriched) = (SELECT COUNT(*) FROM customer) AS passed;

-- name: chk_no_orphan_products
SELECT 'no_orphan_products' AS check_name, COUNT(*) = 0 AS passed
FROM customer c LEFT JOIN dim_product p USING (item_purchased) WHERE p.item_purchased IS NULL;

-- name: chk_no_orphan_states
SELECT 'no_orphan_states' AS check_name, COUNT(*) = 0 AS passed
FROM customer c LEFT JOIN dim_geography g ON g.state = c.location WHERE g.state IS NULL;

-- name: chk_category_matches_product_dimension
SELECT 'fact_category_matches_dim_product' AS check_name, COUNT(*) = 0 AS passed
FROM customer c JOIN dim_product p USING (item_purchased) WHERE p.category <> c.category;

-- name: chk_segments_cover_all_rows
SELECT 'segments_sum_to_orders' AS check_name,
       (SELECT COUNT(*) FROM vw_purchase_enriched WHERE customer_segment IN ('New','Returning','Loyal'))
     = (SELECT COUNT(*) FROM customer) AS passed;

-- name: chk_discount_split_sums
SELECT 'discount_split_sums_to_total' AS check_name,
       (SELECT SUM(purchase_amount) FROM customer WHERE discount_applied = 'Yes')
     + (SELECT SUM(purchase_amount) FROM customer WHERE discount_applied = 'No')
     = (SELECT SUM(purchase_amount) FROM customer) AS passed;
