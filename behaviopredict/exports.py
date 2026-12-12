"""Star-schema CSV exports and expected-value table for the Power BI layer."""
from __future__ import annotations

import pandas as pd

from . import config, kpis

FACT_COLS = [
    "customer_id", "age", "age_group", "gender", "item_purchased", "category", "purchase_amount", "location",
    "season", "review_rating", "review_rating_imputed", "subscription_status", "shipping_type", "discount_applied",
    "previous_purchases", "customer_segment", "payment_method", "frequency_of_purchases", "purchase_frequency_days",
    "spend_band", "rating_band", "is_discounted", "is_subscriber", "indicative_annual_spend",
]


def powerbi_exports(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    fact = df[FACT_COLS].rename(columns={"location": "state"})
    return {
        "fact_purchases": fact,
        "dim_product": df[["item_purchased", "category"]].drop_duplicates().sort_values(["category", "item_purchased"]),
        "dim_geography": pd.read_csv(config.STATE_REGION_CSV),
        "dim_customer_segment": pd.DataFrame({
            "customer_segment": config.SEGMENT_ORDER, "sort_order": [1, 2, 3],
            "definition": ["1 previous purchase", "2-10 previous purchases", "11+ previous purchases"]}),
        "dim_age_group": pd.DataFrame({
            "age_group": config.AGE_GROUP_LABELS, "sort_order": [1, 2, 3, 4],
            "age_range": ["18-31", "32-44", "45-57", "58-70"]}),
        "dim_season": pd.DataFrame({"season": config.SEASON_ORDER, "sort_order": [1, 2, 3, 4]}),
        "dim_spend_band": pd.DataFrame({"spend_band": config.SPEND_BAND_ORDER, "sort_order": [1, 2, 3]}),
    }


def expected_values(df: pd.DataFrame) -> pd.DataFrame:
    """Numbers the Power BI measures must reproduce (Measure, filter context, expected value)."""
    o = kpis.overview(df)
    rows = [("[Total Revenue]", "none", o["total_revenue"]), ("[Orders]", "none", o["orders"]),
            ("[Customers]", "none", o["customers"]), ("[Average Order Value]", "none", o["average_order_value"]),
            ("[Average Rating]", "none", o["avg_review_rating"]), ("[Discount Rate %]", "none", o["discount_rate_pct"]),
            ("[Subscriber Rate %]", "none", o["subscriber_rate_pct"]), ("[Loyal Customer %]", "none", o["loyal_customer_pct"])]
    for dim, col, label in [("category", "category", "category"), ("region", "region", "region"),
                            ("customer_segment", "customer_segment", "customer_segment"),
                            ("season", "season", "season"), ("discount_applied", "discount_applied", "discount_applied")]:
        t = kpis.summarize(df, col) if col != "region" else kpis.region_table(df, "region")
        for _, r in t.iterrows():
            rows.append(("[Total Revenue]", f"{label} = {r[col]}", int(r["revenue"])))
            rows.append(("[Average Order Value]", f"{label} = {r[col]}", float(r["aov"])))
    cp = kpis.customer_pareto(df).set_index("top_customers_pct")["revenue_share_pct"]
    for p_ in (10, 20, 50):
        rows.append((f"[Top {p_}% Customers Revenue Share]", "none", float(cp[p_])))
    rt = kpis.region_table(df, "region")
    for _, r in rt.iterrows():
        rows.append(("[Revenue per State]", f"region = {r['region']}", float(r["revenue_per_state"])))
    return pd.DataFrame(rows, columns=["measure", "filter_context", "expected_value"])


def write_all(df: pd.DataFrame) -> list[str]:
    config.POWERBI_EXPORTS.mkdir(parents=True, exist_ok=True)
    written = []
    for name, frame in powerbi_exports(df).items():
        frame.to_csv(config.POWERBI_EXPORTS / f"{name}.csv", index=False)
        written.append(f"{name}.csv")
    ev = expected_values(df)
    ev.to_csv(config.ROOT / "powerbi" / "expected_values.csv", index=False)
    return written
