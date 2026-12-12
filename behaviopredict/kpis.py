"""Business KPI calculations.

Unit of analysis: each source row is ONE purchase by ONE distinct customer
(customer_id is unique), so "orders" == "customers" in this dataset.

Not computed (no supporting data): revenue over time / MoM / YoY growth, sales vs
target, cost, gross profit, margin, marketing spend, channel, conversion, ROMI,
RFM recency. See docs/data_limitations.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

AMT = "purchase_amount"


def overview(df: pd.DataFrame) -> dict:
    n = len(df)
    return {
        "orders": int(n),
        "customers": int(df["customer_id"].nunique()),
        "total_revenue": int(df[AMT].sum()),
        "average_order_value": round(float(df[AMT].mean()), 2),
        "median_order_value": float(df[AMT].median()),
        "min_order_value": int(df[AMT].min()),
        "max_order_value": int(df[AMT].max()),
        "avg_review_rating": round(float(df["review_rating"].mean()), 2),
        "discount_rate_pct": round(100 * df["is_discounted"].mean(), 2),
        "subscriber_rate_pct": round(100 * df["is_subscriber"].mean(), 2),
        "loyal_customer_pct": round(100 * (df["customer_segment"] == "Loyal").mean(), 2),
        "avg_previous_purchases": round(float(df["previous_purchases"].mean()), 2),
        "categories": int(df["category"].nunique()),
        "products": int(df["item_purchased"].nunique()),
        "states": int(df["location"].nunique()),
    }


def summarize(df: pd.DataFrame, by, sort_by: str = "revenue") -> pd.DataFrame:
    """Standard performance table for any dimension (or list of dimensions)."""
    by = [by] if isinstance(by, str) else list(by)
    g = df.groupby(by, observed=True)
    out = g.agg(
        orders=("customer_id", "count"),
        revenue=(AMT, "sum"),
        aov=(AMT, "mean"),
        avg_rating=("review_rating", "mean"),
        discount_rate_pct=("is_discounted", lambda s: 100 * s.mean()),
        subscriber_rate_pct=("is_subscriber", lambda s: 100 * s.mean()),
        avg_previous_purchases=("previous_purchases", "mean"),
    ).reset_index()
    out["revenue_share_pct"] = 100 * out["revenue"] / out["revenue"].sum()
    out["order_share_pct"] = 100 * out["orders"] / out["orders"].sum()
    out = out.sort_values([sort_by] + by, ascending=[False] + [True] * len(by)).reset_index(drop=True)
    out["revenue_rank"] = out["revenue"].rank(method="min", ascending=False).astype(int)
    return out.round(2)


def region_table(df: pd.DataFrame, by="region") -> pd.DataFrame:
    """Region performance incl. number of states and per-state normalisation.

    Total revenue by region mostly reflects how many states a region contains, so the
    per-state figures are the fair comparison.
    """
    out = summarize(df, by)
    keys = [by] if isinstance(by, str) else list(by)
    n_states = df.groupby(keys)["location"].nunique().rename("states").reset_index()
    out = out.merge(n_states, on=keys)
    out["revenue_per_state"] = (out["revenue"] / out["states"]).round(2)
    out["orders_per_state"] = (out["orders"] / out["states"]).round(2)
    return out


def category_table(df: pd.DataFrame) -> pd.DataFrame:
    """Category performance incl. product count: category totals largely follow how many products it has."""
    out = summarize(df, "category")
    n = df.groupby("category")["item_purchased"].nunique().rename("products").reset_index()
    out = out.merge(n, on="category")
    out["revenue_per_product"] = (out["revenue"] / out["products"]).round(2)
    out["orders_per_product"] = (out["orders"] / out["products"]).round(2)
    return out.sort_values("revenue", ascending=False).reset_index(drop=True)


def subscription_discount_crosstab(df: pd.DataFrame) -> pd.DataFrame:
    ct = df.groupby(["subscription_status", "discount_applied"]).size().unstack(fill_value=0)
    ct["orders"] = ct.sum(axis=1)
    ct["discount_rate_pct"] = (100 * ct.get("Yes", 0) / ct["orders"]).round(2)
    return ct.reset_index()


def with_confidence_interval(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """Mean order value per group with a 95% t-interval (shows how noisy small groups are)."""
    rows = []
    for key, s in df.groupby(by)[AMT]:
        n, m, sd = len(s), s.mean(), s.std(ddof=1)
        h = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n)
        rows.append({by: key, "orders": n, "aov": m, "ci95_low": m - h, "ci95_high": m + h})
    return pd.DataFrame(rows).round(2).sort_values("aov", ascending=False).reset_index(drop=True)


def product_pareto(df: pd.DataFrame) -> pd.DataFrame:
    p = summarize(df, "item_purchased")
    p = p.sort_values(["revenue", "item_purchased"], ascending=[False, True]).reset_index(drop=True)
    p["cumulative_revenue_share_pct"] = p["revenue_share_pct"].cumsum().round(2)
    return p


def top_bottom_products(df: pd.DataFrame, n: int = 10) -> tuple[pd.DataFrame, pd.DataFrame]:
    p = product_pareto(df)[["item_purchased", "revenue", "orders", "aov", "revenue_share_pct", "avg_rating"]]
    top = p.head(n).reset_index(drop=True)
    bottom = p.sort_values(["revenue", "item_purchased"], ascending=[True, True]).head(n).reset_index(drop=True)
    return top, bottom


def top_products_within_category(df: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    p = summarize(df, ["category", "item_purchased"])[["category", "item_purchased", "orders", "revenue"]]
    p = p.sort_values(["category", "orders", "item_purchased"], ascending=[True, False, True])
    p["rank_in_category"] = p.groupby("category").cumcount() + 1
    return p[p["rank_in_category"] <= n].reset_index(drop=True)


def discount_impact(df: pd.DataFrame) -> pd.DataFrame:
    return summarize(df, "discount_applied")


def discount_by_dimension(df: pd.DataFrame, dim: str) -> pd.DataFrame:
    """Average order value with vs without discount for each member of `dim`, with Welch p-values."""
    rows = []
    for key, grp in df.groupby(dim):
        a = grp.loc[grp["is_discounted"] == 1, AMT]
        b = grp.loc[grp["is_discounted"] == 0, AMT]
        t = stats.ttest_ind(a, b, equal_var=False)
        rows.append({
            dim: key,
            "orders": len(grp),
            "discount_rate_pct": 100 * len(a) / len(grp),
            "aov_discounted": a.mean(),
            "aov_full_price": b.mean(),
            "aov_diff": a.mean() - b.mean(),
            "welch_p_value": t.pvalue,
        })
    out = pd.DataFrame(rows).round(3)
    out["bonferroni_significant_0.05"] = out["welch_p_value"] < 0.05 / len(out)
    return out.sort_values("discount_rate_pct", ascending=False).reset_index(drop=True)


def customer_pareto(df: pd.DataFrame, col: str = AMT) -> pd.DataFrame:
    """Share of revenue from the top X% of customers (running total, deterministic ties)."""
    c = df[["customer_id", col]].sort_values([col, "customer_id"], ascending=[False, True]).reset_index(drop=True)
    c["cum_share"] = c[col].cumsum() / c[col].sum()
    n = len(c)
    rows = [{"top_customers_pct": p, "revenue_share_pct": round(100 * c.loc[: int(n * p / 100) - 1, col].sum() / c[col].sum(), 2)}
            for p in (10, 20, 50)]
    return pd.DataFrame(rows)


def customer_value_deciles(df: pd.DataFrame) -> pd.DataFrame:
    """Deciles of indicative annual spend (rank by spend desc, customer_id asc)."""
    c = df[["customer_id", "indicative_annual_spend"]].sort_values(
        ["indicative_annual_spend", "customer_id"], ascending=[False, True]).reset_index(drop=True)
    c["decile"] = (np.arange(len(c)) * 10 // len(c)) + 1
    out = c.groupby("decile")["indicative_annual_spend"].agg(customers="count", indicative_annual_spend="sum").reset_index()
    out["share_pct"] = (100 * out["indicative_annual_spend"] / out["indicative_annual_spend"].sum()).round(2)
    return out.round(2)


def loyalty_bands(df: pd.DataFrame) -> pd.DataFrame:
    bins = [0, 1, 10, 25, 40, 1000]
    labels = ["1", "2-10", "11-25", "26-40", "41+"]
    d = df.assign(previous_purchases_band=pd.cut(df["previous_purchases"], bins=bins, labels=labels))
    return summarize(d, "previous_purchases_band", sort_by="orders").sort_values("previous_purchases_band").reset_index(drop=True)


# --------------------------------------------------------------------------- tests
def _welch(df, col, group, a, b, label):
    x, y = df.loc[df[group] == a, col], df.loc[df[group] == b, col]
    t = stats.ttest_ind(x, y, equal_var=False)
    sp = np.sqrt(((len(x) - 1) * x.var() + (len(y) - 1) * y.var()) / (len(x) + len(y) - 2))
    return {"test": label, "method": "Welch t-test", "metric": col, "statistic": t.statistic,
            "p_value": t.pvalue, "effect": f"mean diff {x.mean() - y.mean():+.2f} ({a} - {b}); Cohen d {(x.mean() - y.mean()) / sp:+.3f}",
            "n": len(df)}


def _anova(df, col, group, label):
    groups = [g[col].values for _, g in df.groupby(group)]
    f = stats.f_oneway(*groups)
    grand = df[col].mean()
    ss_b = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    ss_t = ((df[col] - grand) ** 2).sum()
    return {"test": label, "method": "One-way ANOVA", "metric": col, "statistic": f.statistic,
            "p_value": f.pvalue, "effect": f"eta^2 {ss_b / ss_t:.4f} ({len(groups)} groups)", "n": len(df)}


def _chi2(df, a, b, label):
    ct = pd.crosstab(df[a], df[b])
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    v = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
    return {"test": label, "method": "Chi-square independence", "metric": f"{a} x {b}", "statistic": chi2,
            "p_value": p, "effect": f"Cramer's V {v:.3f}", "n": len(df)}


def _gof(series: pd.Series, label: str):
    counts = series.value_counts()
    chi2, p = stats.chisquare(counts.values)
    return {"test": label, "method": "Chi-square goodness of fit (uniform)", "metric": series.name,
            "statistic": chi2, "p_value": p,
            "effect": f"orders per product {counts.min()}-{counts.max()} (mean {counts.mean():.1f})", "n": int(counts.sum())}


def statistical_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Which observed differences are larger than random noise? (alpha = 0.05, no multiplicity
    correction across this table - read p-values as indicative)."""
    rows = [
        _welch(df, AMT, "discount_applied", "Yes", "No", "Order value: discounted vs full price"),
        _welch(df, AMT, "subscription_status", "Yes", "No", "Order value: subscribers vs non-subscribers"),
        _welch(df, AMT, "gender", "Male", "Female", "Order value: male vs female"),
        _welch(df, "review_rating", "discount_applied", "Yes", "No", "Rating: discounted vs full price"),
        _welch(df, "review_rating", "subscription_status", "Yes", "No", "Rating: subscribers vs non-subscribers"),
    ]
    for dim, lab in [("category", "category"), ("item_purchased", "product"), ("region", "region"),
                     ("location", "state"), ("season", "season"), ("age_group", "age group"),
                     ("customer_segment", "customer segment"), ("shipping_type", "shipping type"),
                     ("payment_method", "payment method"), ("frequency_of_purchases", "purchase frequency")]:
        rows.append(_anova(df, AMT, dim, f"Order value across {lab}"))
    for dim, lab in [("category", "category"), ("item_purchased", "product")]:
        rows.append(_anova(df, "review_rating", dim, f"Rating across {lab}"))
    rows.append(_gof(df["item_purchased"], "Order counts evenly spread across products (goodness of fit)"))
    for cat, g in df.groupby("category"):
        if g["item_purchased"].nunique() > 1:
            rows.append(_gof(g["item_purchased"], f"Order counts evenly spread across {cat} products"))
    rows.append(_chi2(df, "subscription_status", "customer_segment", "Subscription vs customer segment"))
    rows.append(_chi2(df, "discount_applied", "subscription_status", "Discount vs subscription"))
    rows.append(_chi2(df, "discount_applied", "category", "Discount vs category"))
    out = pd.DataFrame(rows)
    out["significant_at_0.05"] = out["p_value"] < 0.05
    out["statistic"] = out["statistic"].round(3)
    out["p_value"] = out["p_value"].map(lambda p: float(f"{p:.4g}"))
    return out


# --------------------------------------------------------------------------- bundle
def all_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    top, bottom = top_bottom_products(df)
    prod_cat = df[["item_purchased", "category"]].drop_duplicates()
    pareto = product_pareto(df).merge(prod_cat, on="item_purchased")
    return {
        "revenue_by_category": category_table(df),
        "product_performance": pareto,
        "top_10_products": top,
        "bottom_10_products": bottom,
        "top_3_products_per_category": top_products_within_category(df),
        "revenue_by_region": region_table(df, "region"),
        "revenue_by_division": region_table(df, ["region", "division"]),
        "subscription_discount_crosstab": subscription_discount_crosstab(df),
        "revenue_by_state": summarize(df, "location"),
        "aov_by_state_ci": with_confidence_interval(df, "location"),
        "revenue_by_season": summarize(df, "season"),
        "category_by_season": summarize(df, ["season", "category"]),
        "category_by_region": summarize(df, ["region", "category"]),
        "spend_band_distribution": summarize(df, "spend_band"),
        "revenue_by_shipping_type": summarize(df, "shipping_type"),
        "revenue_by_payment_method": summarize(df, "payment_method"),
        "customer_segments": summarize(df, "customer_segment"),
        "loyalty_bands": loyalty_bands(df),
        "revenue_by_age_group": summarize(df, "age_group"),
        "revenue_by_gender": summarize(df, "gender"),
        "subscription_comparison": summarize(df, "subscription_status"),
        "purchase_frequency": summarize(df, "frequency_of_purchases"),
        "discount_overall": discount_impact(df),
        "discount_by_category": discount_by_dimension(df, "category"),
        "discount_by_product": discount_by_dimension(df, "item_purchased"),
        "discount_by_segment": discount_by_dimension(df, "customer_segment"),
        "quality_watchlist": quality_watchlist(df, prod_cat),
        "customer_revenue_concentration": customer_pareto(df),
        "customer_value_deciles": customer_value_deciles(df),
        "statistical_tests": statistical_tests(df),
    }


def quality_watchlist(df: pd.DataFrame, prod_cat: pd.DataFrame) -> pd.DataFrame:
    """Top-10-revenue products rated below the overall mean.

    PROFITABILITY PROXY ONLY - there is no cost data, so profit cannot be computed.
    """
    p = product_pareto(df).merge(prod_cat, on="item_purchased")
    overall = df["review_rating"].mean()
    p["rating_vs_overall"] = (p["avg_rating"] - overall).round(2)
    w = p[(p["revenue_rank"] <= 10) & (p["avg_rating"] < overall)]
    return w[["item_purchased", "category", "revenue", "revenue_rank", "avg_rating", "rating_vs_overall"]].reset_index(drop=True)
