"""Reconcile KPIs computed independently in SQL (PostgreSQL) and Python (pandas).

Both sides read the same cleaned data but derive segments, rankings and aggregates with
separate code, so agreement is a real cross-check (not a copy of one into the other).
Power BI is NOT reconciled automatically - see powerbi/expected_values.csv for the
numbers to compare against after building the report.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import kpis

TOL = 0.011  # SQL rounds to 2dp; allow rounding error only


def _cmp(name: str, sql_val, py_val, tol: float = TOL) -> dict:
    s, p = float(sql_val), float(py_val)
    return {"check": name, "sql": s, "python": p, "abs_diff": abs(s - p), "passed": bool(abs(s - p) <= tol)}


def _frame_cmp(name: str, sql: pd.DataFrame, py: pd.DataFrame, key: str, cols: dict[str, str]) -> list[dict]:
    """Compare matching rows (by `key`) column by column; also verifies the member sets match."""
    out = []
    s = sql.set_index(key)
    p = py.set_index(key)
    same_keys = set(s.index) == set(p.index)
    out.append({"check": f"{name}: same members", "sql": len(s), "python": len(p),
                "abs_diff": abs(len(s) - len(p)), "passed": same_keys})
    if not same_keys:
        return out
    for scol, pcol in cols.items():
        diff = (s.loc[p.index, scol].astype(float) - p[pcol].astype(float)).abs().max()
        out.append({"check": f"{name}: {scol}", "sql": float(s[scol].astype(float).sum()),
                    "python": float(p[pcol].astype(float).sum()), "abs_diff": float(diff), "passed": bool(diff <= TOL)})
    return out


def reconcile(df: pd.DataFrame, sql: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows: list[dict] = []
    o = kpis.overview(df)
    k = sql["02_sales_analytics__kpi_overview"].iloc[0]
    for sql_col, py_key in [("orders", "orders"), ("customers", "customers"), ("total_revenue", "total_revenue"),
                            ("aov", "average_order_value"), ("median_order_value", "median_order_value"),
                            ("min_order_value", "min_order_value"), ("max_order_value", "max_order_value"),
                            ("avg_review_rating", "avg_review_rating"), ("discount_rate_pct", "discount_rate_pct"),
                            ("subscriber_rate_pct", "subscriber_rate_pct")]:
        rows.append(_cmp(f"KPI {py_key}", k[sql_col], o[py_key]))

    t = kpis.all_tables(df)
    rows += _frame_cmp("revenue by category", sql["02_sales_analytics__revenue_by_category"], t["revenue_by_category"],
                       "category", {"products": "products", "orders": "orders", "revenue": "revenue", "revenue_per_product": "revenue_per_product",
                                    "aov": "aov", "revenue_share_pct": "revenue_share_pct"})
    rows += _frame_cmp("product performance", sql["02_sales_analytics__product_performance_pareto"], t["product_performance"],
                       "item_purchased", {"orders": "orders", "revenue": "revenue", "revenue_share_pct": "revenue_share_pct"})
    # rank + running total: compare in ranked order (deterministic tie-break on both sides)
    sp = sql["02_sales_analytics__product_performance_pareto"].sort_values("revenue_rank")
    pp = t["product_performance"]
    rows.append({"check": "product ranking order identical", "sql": 0, "python": 0, "abs_diff": 0,
                 "passed": list(sp["item_purchased"]) == list(pp["item_purchased"])})
    rows.append(_cmp("product cumulative share (max abs diff)", 0,
                     np.abs(sp["cumulative_revenue_share_pct"].astype(float).values - pp["cumulative_revenue_share_pct"].values).max(), tol=0.02))
    rows.append({"check": "top 10 products identical (order + revenue)",
                 "sql": 0, "python": 0, "abs_diff": 0,
                 "passed": list(zip(sql["02_sales_analytics__top_10_products"]["item_purchased"],
                                    sql["02_sales_analytics__top_10_products"]["revenue"].astype(float)))
                 == list(zip(t["top_10_products"]["item_purchased"], t["top_10_products"]["revenue"].astype(float)))})
    rows.append({"check": "bottom 10 products identical (order + revenue)",
                 "sql": 0, "python": 0, "abs_diff": 0,
                 "passed": list(zip(sql["02_sales_analytics__bottom_10_products"]["item_purchased"],
                                    sql["02_sales_analytics__bottom_10_products"]["revenue"].astype(float)))
                 == list(zip(t["bottom_10_products"]["item_purchased"], t["bottom_10_products"]["revenue"].astype(float)))})
    rows += _frame_cmp("revenue by region", sql["02_sales_analytics__revenue_by_region"], t["revenue_by_region"], "region",
                       {"states": "states", "orders": "orders", "revenue": "revenue", "revenue_per_state": "revenue_per_state"})
    rows += _frame_cmp("revenue by state", sql["02_sales_analytics__revenue_by_state_ranked"].rename(columns={"state": "location"}),
                       t["revenue_by_state"], "location", {"orders": "orders", "revenue": "revenue", "aov": "aov"})
    rows += _frame_cmp("revenue by season", sql["02_sales_analytics__revenue_by_season"], t["revenue_by_season"], "season",
                       {"orders": "orders", "revenue": "revenue", "aov": "aov"})
    rows += _frame_cmp("order value bands", sql["02_sales_analytics__order_value_bands"], t["spend_band_distribution"], "spend_band",
                       {"orders": "orders", "revenue": "revenue"})
    rows += _frame_cmp("discount overall", sql["03_discount_and_profitability_scope__discount_overall"], t["discount_overall"],
                       "discount_applied", {"orders": "orders", "revenue": "revenue", "aov": "aov", "avg_rating": "avg_rating"})
    rows += _frame_cmp("discount by category", sql["03_discount_and_profitability_scope__discount_by_category"],
                       t["discount_by_category"], "category",
                       {"aov_discounted": "aov_discounted", "aov_full_price": "aov_full_price", "discount_rate_pct": "discount_rate_pct"})
    rows += _frame_cmp("discount by product", sql["03_discount_and_profitability_scope__discount_by_product"],
                       t["discount_by_product"], "item_purchased",
                       {"discount_rate_pct": "discount_rate_pct", "aov_discounted": "aov_discounted", "aov_full_price": "aov_full_price"})
    rows += _frame_cmp("customer segments", sql["04_customer_analytics__customer_segments"], t["customer_segments"], "customer_segment",
                       {"customers": "orders", "revenue": "revenue", "aov": "aov", "revenue_share_pct": "revenue_share_pct",
                        "subscriber_rate_pct": "subscriber_rate_pct"})
    rows += _frame_cmp("loyalty bands", sql["04_customer_analytics__loyalty_bands"],
                       t["loyalty_bands"].rename(columns={"previous_purchases_band": "previous_purchases_band"}),
                       "previous_purchases_band", {"customers": "orders", "revenue": "revenue", "aov": "aov"})
    rows += _frame_cmp("age groups", sql["04_customer_analytics__age_group_contribution"], t["revenue_by_age_group"], "age_group",
                       {"customers": "orders", "revenue": "revenue", "aov": "aov"})
    rows += _frame_cmp("subscription", sql["04_customer_analytics__subscription_comparison"], t["subscription_comparison"],
                       "subscription_status", {"customers": "orders", "avg_spend": "aov", "total_revenue": "revenue"})
    rows += _frame_cmp("customer revenue concentration", sql["04_customer_analytics__customer_revenue_concentration"],
                       t["customer_revenue_concentration"], "top_customers_pct", {"revenue_share_pct": "revenue_share_pct"})
    rows += _frame_cmp("customer value deciles", sql["04_customer_analytics__customer_value_deciles"], t["customer_value_deciles"],
                       "decile", {"customers": "customers", "share_pct": "share_pct"})

    # original questions, re-derived in pandas
    q1 = sql["05_original_business_questions__q01_revenue_by_gender"].set_index("gender")["revenue"].astype(float)
    g = df.groupby("gender")["purchase_amount"].sum()
    rows.append(_cmp("original Q1 revenue (female)", q1["Female"], g["Female"]))
    rows.append(_cmp("original Q1 revenue (male)", q1["Male"], g["Male"]))
    q2 = sql["05_original_business_questions__q02_discount_users_above_average"]
    py_q2 = df[(df["discount_applied"] == "Yes") & (df["purchase_amount"] >= df["purchase_amount"].mean())]
    rows.append(_cmp("original Q2 row count", len(q2), len(py_q2), tol=0))
    q7 = sql["05_original_business_questions__q07_customer_segments"].set_index("customer_segment")["Number of Customers"]
    seg = df["customer_segment"].value_counts()
    for s_ in ("New", "Returning", "Loyal"):
        rows.append(_cmp(f"original Q7 {s_}", q7[s_], seg[s_], tol=0))
    q9 = sql["05_original_business_questions__q09_repeat_buyers_subscription"].set_index("subscription_status")["repeat_buyers"]
    py9 = df[df["previous_purchases"] > 5]["subscription_status"].value_counts()
    for s_ in ("Yes", "No"):
        rows.append(_cmp(f"original Q9 repeat buyers subscription={s_}", q9[s_], py9[s_], tol=0))
    return pd.DataFrame(rows)
