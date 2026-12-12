# Data limitations and scope decisions

The source file `data/raw/customer_shopping_behavior.csv` contains 3,900 rows x 18 columns: one purchase per customer
(`customer_id` is unique), with demographics, product, amount, US state, season, rating, shipping, payment,
subscription, discount, previous purchases and stated purchase frequency.

It does **not** contain: order dates, order ids, costs, margins, sales targets, marketing spend, channels, campaigns,
impressions or conversions, review text, or more than one order per customer.

## Mapping of the requested capabilities

| Requested | Status | Reason / what was done |
|---|---|---|
| Total revenue, AOV, order volume | Implemented | Python, SQL, DAX spec |
| Monthly / quarterly / yearly sales | **Not possible** | No date column. Season is the only time-like field and is analysed. |
| MoM / YoY growth, running totals over time | **Not possible** | No dates. Running totals are over rankings (Pareto) only. |
| Sales target vs actual | **Not possible** | No target data. |
| Product, category, top/bottom 10, regional performance | Implemented | State -> U.S. Census region via public lookup (`data/reference`). |
| Customer purchasing trends | Partial | Loyalty (previous purchases) and stated frequency; no behavioural time series. |
| Revenue and cost, gross profit, margin, product/category/region profitability, profit trends | **Not possible** | No cost data; none was assumed. |
| Discount impact | Implemented (limited) | Compares order value and rating with vs without discount. Unknown whether `purchase_amount` is pre- or post-discount, so margin impact is unknown; no causal claim. |
| High-revenue low-profit products | **Not possible** | Replaced by a clearly labelled quality-risk proxy (top-10 revenue products with below-average rating). |
| Campaign performance, spend, channel revenue, acquisition, conversion, ROMI | **Not possible** | No marketing data. `promo_code_used` was identical to `discount_applied` (checked) and is treated as discounts. |
| RFM / recency / cohorts / retention | **Not possible** | No dates. |
| Power BI file | Specification only | See `powerbi/dashboard_build_guide.md`; `.pbix` could not be edited or opened. |

## Data quality notes
- 37 missing `review_rating` values (0.95%) filled with the category median (original rule) and flagged; the effect on the
  average rating is immaterial (see `reports/data_quality_report.md`).
- Overlapping frequency labels: "Fortnightly" and "Bi-Weekly" are both mapped to 14 days, "Quarterly" and "Every 3 Months" to 90.
  "Bi-Weekly" could mean twice weekly; the original interpretation was kept. Affects only `purchase_frequency_days` and
  `indicative_annual_spend`.
- `indicative_annual_spend` repeats one observed ticket at the stated frequency. It is an assumption, not observed revenue.
- Distributions are near-uniform (e.g. order value $20-$100, products evenly ordered), consistent with synthetic data. Business
  conclusions should be treated as illustrative.
