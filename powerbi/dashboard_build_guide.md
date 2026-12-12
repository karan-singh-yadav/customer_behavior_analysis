# Power BI dashboard - build guide

> **Status.** Power BI Desktop is not available where this repository was upgraded, and the `.pbix`
> `DataModel` is a compressed binary that cannot be safely edited by script. So the report was
> **not** rebuilt. This guide, [`dax_measures.dax`](dax_measures.dax), [`data_model.md`](data_model.md),
> [`theme.json`](theme.json) and the CSV exports specify it completely. The original
> `customer_behavior_dashboard.pbix` is preserved unchanged. A Python preview of the executive page is in
> `reports/figures/00_executive_overview.png` (clearly labelled as *not* Power BI).

Estimated build time: 1-2 hours. Canvas 16:9 (1280 x 720), Segoe UI, theme `theme.json`
(*View -> Themes -> Browse for themes*).

## What the data can and cannot support

| Requested page / visual | Supported? | What to do |
|---|---|---|
| Revenue trend, MoM / YoY, target vs actual | **No** - no date or target column | Do not build. Use season as the only calendar-like view. |
| Profit, margin, cost | **No** - no cost data | Do not build. Page 3 is a discount & revenue-quality page. |
| Marketing performance page | **No** - no spend, channel, campaign, conversion | Page omitted. (`promo_code_used` was identical to `discount_applied` and is analysed as discounts.) |
| Product / category / region / state / segment performance | Yes | Pages 1-2, 4 |

## Pages

### 1. Executive Overview
- **KPI cards** (top row, one measure each): `[Total Revenue]` ($ #,0), `[Orders]`, `[Average Order Value]` ($ 0.00), `[Average Rating]` (0.00), `[Discount Rate %]`, `[Subscriber Rate %]`.
- **Revenue by category** - clustered column: axis `dim_product[category]`, values `[Total Revenue]`; tooltip `[Revenue Share %]`, `[Products Sold]`, `[Revenue per Product]`.
- **Revenue per state by region** - clustered column: axis `dim_geography[region]`, values `[Revenue per State]`; tooltip `[Total Revenue]`, `[States Active]`.
- **Revenue by customer segment** - donut: legend `dim_customer_segment[customer_segment]`, values `[Total Revenue]`.
- **Top 5 products** - bar: `dim_product[item_purchased]` by `[Total Revenue]`, visual filter *Top N = 5*.
- **Revenue by season** - column: `dim_season[season]` (sort by `sort_order`).
- **Slicers** (sync across pages 1-4): category, region, season, customer segment, age group, gender (`fact_purchases[gender]`), subscription status, discount applied.
- Footer text box bound to `[Data Note]`.

### 2. Sales Performance
- **Product ranking**: bar of `item_purchased` by `[Total Revenue]`; two copies with *Top N = 10* and *Bottom N = 10*. Data labels on.
- **Pareto**: columns `[Total Revenue]` + line `[Cumulative Revenue Share %]`, axis `item_purchased` sorted by revenue desc.
- **State map** (filled map) coloured by `[Total Revenue]` and a **ranked table**: `state`, `[Total Revenue]`, `[Average Order Value]`, `[State Revenue Rank]`.
- **Region x category matrix**: rows `region`, columns `category`, values `[Total Revenue]`.
- **Order value bands**: column `dim_spend_band[spend_band]` with `[Orders]` and `[Revenue Share %]`.
- **AOV by category** with `[AOV Index (100 = average)]` in tooltip.
- **Drill-through**: create hidden page **Product Detail** (drill-through field `dim_product[item_purchased]`) showing KPI cards, AOV by discount, rating distribution, revenue by region. Create hidden page **State Detail** (field `dim_geography[state]`) likewise. Add a back button.

### 3. Discount & Revenue Quality *(stands in for "Profitability Analysis")*
> Margin cannot be computed. This page shows only what the data supports and states that in a visible text box.
- Cards: `[Discount Rate %]`, `[AOV (Discounted)]`, `[AOV (Full Price)]`, `[AOV Gap (Discounted - Full Price)]`.
- **Revenue split**: stacked bar of `[Revenue (Discounted)]` vs `[Revenue (Full Price)]` by category.
- **Discount rate by product**: bar of `[Discount Rate %]` by `item_purchased`.
- **Quality watchlist**: table `item_purchased`, `[Total Revenue]`, `[Product Revenue Rank]`, `[Average Rating]`, `[Rating vs Overall]`, `[Quality Watchlist Flag]`, filtered to *Watch*.
- **Subscription x discount**: matrix rows `subscription_status`, columns `discount_applied`, values `[Orders]` (shows every subscriber is discounted).
- Text box: "No cost data in source: gross profit and margin are not calculated."

### 4. Customer Insights
- Cards: `[Customers]`, `[Loyal Customer %]`, `[Avg Previous Purchases]`, `[Top 20% Customers Revenue Share]`.
- **Segments**: columns `customer_segment` with `[Customers]`, `[Revenue Share %]`, `[Average Order Value]`.
- **Age group x gender**: clustered column `age_group`, legend `gender`, values `[Total Revenue]`.
- **Subscribers vs non-subscribers**: `[AOV (Subscribers)]` vs `[AOV (Non-subscribers)]`, `[Subscriber Rate %]` by segment.
- **Purchase frequency**: bar `frequency_of_purchases` (sort by `purchase_frequency_days`) with `[Customers]`; second visual `[Indicative Annual Spend]` (label it "assumption-based").
- **Shipping / payment**: two bars of `[Orders]` and `[Average Order Value]`.

### 5. Marketing Performance
**Not built.** The dataset has no campaign, channel, spend, impression or conversion fields, so no
marketing KPI (ROMI, CAC, conversion) can be computed. Add the page only after such data exists.

## Interactivity checklist
- *Format -> Edit interactions*: slicers filter all visuals; Pareto and KPI cards excluded from cross-highlighting where it would be misleading.
- Bookmarks: "Reset filters", "Subscribers only", "Discounted only".
- Tooltip page showing `[Total Revenue]`, `[Orders]`, `[Average Order Value]`, `[Average Rating]`.
- Conditional formatting on rankings (data bars) and on `[Quality Watchlist Flag]`.

## Reconciliation (required before publishing)
1. Add a temporary table visual per filter context in [`expected_values.csv`](expected_values.csv).
2. Every measure must equal `expected_value` (percentages in percentage points; AOV to 2 dp).
3. Record the result in `docs/powerbi_reconciliation.md`. **This step has not been performed** - the numbers in `expected_values.csv` come from the Python pipeline, which itself reconciles to PostgreSQL (see `reports/reconciliation_report.csv`).
