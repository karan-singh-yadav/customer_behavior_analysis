# Business insights report

**Scope.** 3,900 purchases, each by a different customer, in one snapshot. Revenue is `purchase_amount`.
There are no dates, costs, targets or marketing fields, so **growth, profitability and marketing ROI are not analysed**
(see [`docs/data_limitations.md`](../docs/data_limitations.md)). All numbers come from `reports/tables/` and
`reports/sql_results/`, which reconcile between Python and PostgreSQL. Significance tests are in
`reports/tables/statistical_tests.csv` (alpha 0.05, no multiplicity correction).

## The headline finding

**Revenue is spread very evenly, and most of the differences a dashboard will show are within random noise.**
Order value is a flat $20-$100 range averaging **$59.76** (median $60). Across 13 dimensions tested
(category, product, region, state, season, age group, segment, shipping, payment, frequency, gender, subscription, discount)
only **season** shows a statistically detectable difference in order value, and it is small (about $3, effect size
eta-squared 0.003). Rankings of "best" and "worst" products, regions or states should therefore not be read as proof of real
performance gaps without more data.

## Revenue drivers

- **Total revenue $233,081 from 3,900 orders; AOV $59.76.** Because every customer appears once, revenue
  differences between any two groups are driven mainly by **how many customers** each group has, not by how much each spends.
- **Category totals follow product count.** Clothing $104,264 (44.7%), Accessories $74,200 (31.8%), Footwear $36,093 (15.5%),
  Outerwear $18,524 (8.0%). But they have 11, 8, 4 and 2 products respectively, and revenue per product is almost identical
  ($9,479 / $9,275 / $9,023 / $9,262). Outerwear is small because it has two products, not because each sells worse.
- **Larger orders carry the revenue.** Orders above $70 are 37.1% of orders but 53.2% of revenue; orders of $40 or less
  are 27.2% of orders and 13.6% of revenue.
- **Seasonality is the one detectable pattern.** Fall leads ($60,018; AOV $61.56) and Summer is lowest ($55,777; AOV $58.41,
  23.9% of revenue). Statistically real (p = 0.011) but modest.

## Best-performing products

Top five by revenue: Blouse $10,410, Shirt $10,332, Dress $10,320, Pants $10,090, Jewelry $10,010. The top 10 of 25 products
produce 42.4% of revenue (an even spread would give 40%). Within categories the most-ordered are Jewelry (Accessories),
Blouse and Pants (Clothing; tied at 171 orders), Sandals (Footwear) and Jacket (Outerwear).

**Caution:** order counts per product are statistically indistinguishable from an even split (goodness-of-fit p = 0.73;
orders range 124-171). The ranking is real arithmetic but weak evidence of genuine product-level demand differences.

## Weak-performing regions and states

- By total revenue: South $75,275, West $62,289, Midwest $55,584, **Northeast $39,933 (17.1%)**.
- That order mostly reflects state count (16, 13, 12 and 9 states). **Per state** the regions are within 8%:
  West $4,791, South $4,705, Midwest $4,632, Northeast $4,437. The Northeast is the lowest on both measures, but the difference
  is not significant (p = 0.17).
- Lowest state by revenue: **Kansas $3,437 (63 orders, AOV $54.56)**; highest: Montana $5,784. State differences in order
  value are not significant overall (p = 0.097); 4 of 50 states (Alaska, Pennsylvania, Arizona, Connecticut) have a confidence interval that
  excludes the overall AOV, about what chance alone would produce.

## Profitability

**Cannot be assessed.** There is no cost, COGS or margin data, and the data does not say whether `purchase_amount` is before or after
discount. No profit figure was estimated. The only related, supportable view is a quality-risk proxy: of the top 10 revenue products,
**Shirt (rating 3.62, #2 by revenue)** and **Blouse (3.68, #1)** sit furthest below the 3.75 average rating. Rating differences
between products are not significant (p = 0.66), so treat this as a watch item only.

## Discount effectiveness

- **43.0% of orders (1,677) carry a discount**, generating 42.7% of revenue.
- **No measurable uplift.** Discounted orders average **$59.28** vs **$60.13** at full price (difference -$0.85, p = 0.27), with
  the same rating (3.74 vs 3.76, p = 0.44). By category the gap goes both ways (Outerwear -$3.34, Accessories -$2.40,
  Clothing -$0.47, Footwear +$2.72), none significant after correction.
- **Discounts are tied to the subscription programme.** All 1,053 subscribers (27.0% of customers) received a discount, as did
  624 of 2,847 non-subscribers (21.9%). Discount rate by product runs 32.7% (Socks) to 50.0% (Hat), around the 43% average.
- This analysis cannot say whether discounts *caused* sales, because there is no no-discount comparison for the same customers.

## Customer contribution

- **Loyal customers (11+ previous purchases) are 79.9% of customers and 79.6% of revenue**; Returning 18.0% / 18.3%;
  New (1 previous purchase) only 83 customers, 2.1%. Order value is the same across segments (p = 0.33).
- **No customer-concentration risk.** The top 10% of customers generate 16.2% of revenue and the top 20% generate 31.0%
  (an even spread would give 10% and 20%).
- **Subscribers do not spend more** ($59.49 vs $59.87, p = 0.66). Subscriber share rises with loyalty (New 18.1%, Returning 24.1%,
  Loyal 27.9%), a small association (Cramer's V 0.044, p = 0.023).
- **Men are 68.0% of customers and 67.7% of revenue**; women spend the same per order ($60.25 vs $59.54, p = 0.38). The gap is
  customer count, not spend.
- *Indicative only (assumption-based):* repeating each ticket at the customer's stated frequency, the top 10% of customers account for
  35.2% of indicative annual spend, and the 13.8% who say they buy weekly account for 40.7%. This is driven entirely by stated
  frequency, not observed behaviour.

## Improvement opportunities (grounded in the results above)

1. **Re-test the discount policy.** 43% of orders are discounted with no visible lift in order value or rating. Run a controlled
   test (discount vs none for comparable customers) and capture cost data to learn whether discounts pay for themselves.
   *Evidence:* AOV gap -$0.85, p = 0.27.
2. **Review the subscription programme's value.** Its main observable effect is that members always get a discount; they do not
   spend more. Consider whether the benefit is worth its cost, or add benefits beyond price. *Evidence:* $59.49 vs $59.87; 100% discount rate.
3. **Grow the customer base rather than ticket size.** Order value is flat across every segment, so revenue scales with
   customer count. The least-served group by count is women (32% of customers) and new customers (2%); acquisition there has the clearest
   headroom. *Evidence:* equal AOV, large count gaps.
4. **Decide range depth by product count.** Category revenue per product is almost constant ($9.0k-$9.5k), so adding products to Outerwear/Footwear
   is the main lever for growing those categories, if per-product sales hold. *Evidence:* revenue per product by category.
5. **Plan for a Summer dip.** Summer has the lowest revenue and AOV. A modest summer-specific promotion or assortment is worth testing.
   *Evidence:* $55,777 vs $60,018 in Fall, p = 0.011 (small effect).
6. **Watch Shirt and Blouse ratings.** They are top-two products by revenue with below-average ratings; check review text/returns if available.
7. **Fix the data before the next analysis.** Add order dates, cost, channel/campaign and spend, and multiple orders per customer. That
   unlocks growth, margin, marketing ROI, RFM and cohort analysis, which the current data cannot answer.

## What this analysis cannot conclude
Growth or trends; profit or margin; marketing effectiveness; causal effects of discounts or subscriptions; whether the data
reflects a real business (the near-uniform distributions suggest it may be synthetic, as the original README stated).
