# KPI definitions

Unit of analysis: one row = one purchase by one distinct customer, so **orders = customers**.

| KPI | Definition | Python | SQL | DAX |
|---|---|---|---|---|
| Total Revenue | Sum of `purchase_amount` | `kpis.overview` | `kpi_overview` | `[Total Revenue]` |
| Orders / Customers | Row count / distinct `customer_id` | same | same | `[Orders]`, `[Customers]` |
| Average Order Value (AOV) | Total Revenue / Orders | same | same | `[Average Order Value]` |
| Revenue Share % | Group revenue / total revenue | `summarize` | window `SUM() OVER ()` | `[Revenue Share %]` |
| Revenue per State / Product | Revenue / distinct states (products) in scope | `region_table`, `category_table` | `revenue_by_region/category` | `[Revenue per State]` |
| AOV Index | Group AOV / overall AOV x 100 | - | `aov_index_by_category` | `[AOV Index (100 = average)]` |
| Cumulative Revenue Share | Running share over products ranked by revenue (ties alphabetical) | `product_pareto` | `product_performance_pareto` | `[Cumulative Revenue Share %]` |
| Discount Rate % | Orders with `discount_applied = Yes` / orders | same | same | `[Discount Rate %]` |
| AOV gap (discounted - full price) | Difference of mean order value | `discount_impact` | `discount_by_category` | `[AOV Gap ...]` |
| Subscriber Rate % | Subscribers / customers | same | same | `[Subscriber Rate %]` |
| Customer segment | New: <=1 previous purchases; Returning: 2-10; Loyal: 11+ | `features` | `vw_purchase_enriched` | `dim_customer_segment` |
| Age group | Quartile bands of age: <=31, 32-44, 45-57, 58+ | `features` | loaded column | `dim_age_group` |
| Spend band | Low <=40, Medium 41-70, High >70 | `features` | view | `dim_spend_band` |
| Top X% customers revenue share | Revenue of top X% customers by order value / total | `customer_pareto` | `customer_revenue_concentration` | `[Top 20% Customers Revenue Share]` |
| Indicative annual spend | `purchase_amount x 365 / purchase_frequency_days` (assumption-based) | `features` | view | `[Indicative Annual Spend]` |

**Not defined (no data):** growth rates, target attainment, gross profit, margin, CAC, conversion, ROMI, RFM scores.
