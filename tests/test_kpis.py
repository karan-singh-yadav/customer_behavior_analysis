import numpy as np
import pandas as pd
import pytest

from behaviopredict import kpis


def mini():
    """Hand-computable frame: 4 orders."""
    return pd.DataFrame({
        "customer_id": [1, 2, 3, 4],
        "purchase_amount": [20, 40, 60, 80],
        "review_rating": [3.0, 4.0, 4.0, 5.0],
        "is_discounted": [1, 0, 1, 0],
        "is_subscriber": [1, 0, 0, 0],
        "previous_purchases": [1, 5, 20, 30],
        "customer_segment": ["New", "Returning", "Loyal", "Loyal"],
        "category": ["A", "A", "B", "B"],
        "item_purchased": ["x", "y", "z", "z"],
        "location": ["S1", "S1", "S2", "S2"],
        "region": ["R", "R", "R", "R"],
        "discount_applied": ["Yes", "No", "Yes", "No"],
        "indicative_annual_spend": [10.0, 20.0, 30.0, 40.0],
    })


def test_overview_hand_computed():
    o = kpis.overview(mini())
    assert o["total_revenue"] == 200 and o["orders"] == 4
    assert o["average_order_value"] == 50.0 and o["median_order_value"] == 50.0
    assert o["discount_rate_pct"] == 50.0 and o["subscriber_rate_pct"] == 25.0
    assert o["loyal_customer_pct"] == 50.0


def test_summarize_shares_sum_to_100():
    t = kpis.summarize(mini(), "category")
    assert t["revenue_share_pct"].sum() == pytest.approx(100, abs=0.01)
    a = t.set_index("category")
    assert a.loc["A", "revenue"] == 60 and a.loc["B", "revenue"] == 140
    assert a.loc["B", "revenue_rank"] == 1


def test_pareto_cumulative_ends_at_100():
    p = kpis.product_pareto(mini())
    assert p["cumulative_revenue_share_pct"].iloc[-1] == pytest.approx(100, abs=0.05)
    assert p["revenue"].is_monotonic_decreasing


def test_customer_concentration_hand_computed():
    d = pd.concat([mini()] * 5, ignore_index=True)
    d["customer_id"] = range(len(d))  # 20 customers; top 10% = 2 customers = 80+80
    r = kpis.customer_pareto(d).set_index("top_customers_pct")["revenue_share_pct"]
    assert r[10] == pytest.approx(100 * 160 / 1000, abs=0.01)


def test_deciles_cover_everyone():
    d = pd.concat([mini()] * 5, ignore_index=True)
    d["customer_id"] = range(len(d))
    t = kpis.customer_value_deciles(d)
    assert t["customers"].sum() == 20 and t["share_pct"].sum() == pytest.approx(100, abs=0.05)


def test_real_data_totals_consistent(df):
    t = kpis.all_tables(df)
    total = df["purchase_amount"].sum()
    for k in ["revenue_by_category", "revenue_by_region", "revenue_by_state", "revenue_by_season",
              "customer_segments", "revenue_by_age_group", "revenue_by_gender", "discount_overall",
              "revenue_by_shipping_type", "revenue_by_payment_method"]:
        assert t[k]["revenue"].sum() == total, k
        assert t[k]["orders"].sum() == len(df), k
    assert len(t["top_10_products"]) == 10 and len(t["bottom_10_products"]) == 10
    assert t["top_10_products"]["revenue"].min() >= t["bottom_10_products"]["revenue"].max()
    assert t["revenue_by_region"]["states"].sum() == 50


def test_known_headline_values(df):
    """Regression guard on the delivered dataset."""
    o = kpis.overview(df)
    assert (o["total_revenue"], o["orders"]) == (233081, 3900)
    assert o["average_order_value"] == 59.76
    ct = kpis.subscription_discount_crosstab(df).set_index("subscription_status")
    assert ct.loc["Yes", "discount_rate_pct"] == 100.0  # every subscriber is discounted


def test_statistical_tests_shape(df):
    t = kpis.statistical_tests(df)
    assert t["p_value"].between(0, 1).all()
    row = t[t["test"] == "Order value: discounted vs full price"].iloc[0]
    assert not row["significant_at_0.05"]
