"""Exploratory data analysis charts (Matplotlib + Seaborn). Figures are saved to reports/figures."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from . import config, kpis

NAVY, TEAL, ORANGE, GREY, RED = "#1F3A5F", "#2A9D8F", "#E9A23B", "#8A94A6", "#C8553D"
sns.set_theme(style="whitegrid", context="notebook", rc={
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "axes.titlesize": 12, "figure.dpi": 110, "savefig.dpi": 130, "axes.grid.axis": "y"})


def _save(fig, name: str) -> str:
    config.FIGURES.mkdir(parents=True, exist_ok=True)
    path = config.FIGURES / f"{name}.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path.name


def _hgrid(*axes):
    for a in axes:
        a.grid(axis="y", visible=False); a.grid(axis="x", visible=True)


def _money(ax, axis="x"):
    fmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:,.0f}")
    (ax.xaxis if axis == "x" else ax.yaxis).set_major_formatter(fmt)


def fig_category(df):
    t = kpis.summarize(df, "category")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(t["category"], t["revenue"], color=NAVY)
    for i, r in t.iterrows():
        ax.text(i, r["revenue"], f"${r['revenue']:,.0f}\n{r['revenue_share_pct']:.1f}%", ha="center", va="bottom", fontsize=9)
    ax.set_title("Revenue by category"); ax.set_ylabel("Revenue (USD)"); _money(ax, "y")
    ax.set_ylim(0, t["revenue"].max() * 1.18)
    return _save(fig, "01_revenue_by_category")


def fig_top_bottom(df):
    top, bottom = kpis.top_bottom_products(df)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharex=True)
    mean_rev = kpis.product_pareto(df)["revenue"].mean()
    for ax, d, title, c in [(axes[0], top, "Top 10 products by revenue", TEAL), (axes[1], bottom, "Bottom 10 products by revenue", RED)]:
        d = d.iloc[::-1]
        ax.barh(d["item_purchased"], d["revenue"], color=c)
        ax.axvline(mean_rev, color=GREY, ls="--", lw=1)
        ax.set_title(title); _money(ax)
        for y, v in enumerate(d["revenue"]):
            ax.text(v, y, f" ${v:,.0f}", va="center", fontsize=8)
    _hgrid(*axes)
    axes[1].text(mean_rev, -0.9, "avg product", color=GREY, fontsize=8, ha="center")
    fig.suptitle("Product revenue ranking (all 25 products sit within a narrow band - see statistical tests)", y=1.02, fontsize=10)
    return _save(fig, "02_top_bottom_products")


def fig_pareto(df):
    p = kpis.product_pareto(df)
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.bar(p["item_purchased"], p["revenue"], color=NAVY)
    ax.set_ylabel("Revenue (USD)"); _money(ax, "y"); plt.setp(ax.get_xticklabels(), rotation=60, ha="right")
    ax2 = ax.twinx(); ax2.plot(p["item_purchased"], p["cumulative_revenue_share_pct"], color=ORANGE, marker="o", ms=3)
    ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative revenue share (%)"); ax2.grid(False)
    ax2.plot(p["item_purchased"], np.linspace(100 / len(p), 100, len(p)), color=GREY, ls=":", lw=1)
    ax.set_title("Product revenue Pareto (dotted = perfectly even spread)")
    return _save(fig, "03_product_pareto")


def fig_region(df):
    r = kpis.region_table(df, "region").sort_values("revenue", ascending=False)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].bar(r["region"], r["revenue"], color=NAVY); axes[0].set_title("Total revenue by region"); _money(axes[0], "y")
    axes[1].bar(r["region"], r["revenue_per_state"], color=TEAL); axes[1].set_title("Revenue per state by region"); _money(axes[1], "y")
    for ax, col in zip(axes, ["revenue", "revenue_per_state"]):
        for i, (v, n) in enumerate(zip(r[col], r["states"])):
            ax.text(i, v, f"${v:,.0f}\n({n} states)" if col == "revenue" else f"${v:,.0f}", ha="center", va="bottom", fontsize=8)
        ax.set_ylim(0, r[col].max() * 1.2)
    fig.suptitle("Region totals largely reflect state count; per-state revenue is much flatter", y=1.02, fontsize=10)
    return _save(fig, "04_region_performance")


def fig_states(df):
    s = kpis.summarize(df, "location")
    sel = pd.concat([s.head(10), s.tail(10)])
    fig, ax = plt.subplots(figsize=(7, 6.5))
    colors = [TEAL] * 10 + [RED] * 10
    ax.barh(sel["location"][::-1], sel["revenue"][::-1], color=colors[::-1])
    ax.axvline(s["revenue"].mean(), color=GREY, ls="--", lw=1)
    ax.set_title("Top 10 and bottom 10 states by revenue"); _money(ax); _hgrid(ax)
    return _save(fig, "05_state_top_bottom")


def fig_state_aov_ci(df):
    ci = kpis.with_confidence_interval(df, "location").sort_values("aov")
    overall = df["purchase_amount"].mean()
    fig, ax = plt.subplots(figsize=(7, 9))
    y = np.arange(len(ci))
    sig = (ci["ci95_low"] > overall) | (ci["ci95_high"] < overall)
    ax.hlines(y, ci["ci95_low"], ci["ci95_high"], color=np.where(sig, RED, GREY), lw=1.5)
    ax.scatter(ci["aov"], y, color=np.where(sig, RED, NAVY), s=14, zorder=3)
    ax.axvline(overall, color=ORANGE, lw=1.5, label=f"Overall AOV ${overall:.2f}")
    ax.set_yticks(y); ax.set_yticklabels(ci["location"], fontsize=7); _money(ax)
    ax.set_title("Average order value by state with 95% confidence interval"); ax.legend(loc="lower right"); _hgrid(ax)
    return _save(fig, "06_state_aov_confidence_intervals")


def fig_season(df):
    t = kpis.summarize(df, "season").set_index("season").loc[config.SEASON_ORDER].reset_index()
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    axes[0].bar(t["season"], t["revenue"], color=NAVY); axes[0].set_title("Revenue by season"); _money(axes[0], "y")
    axes[1].bar(t["season"], t["aov"], color=TEAL); axes[1].set_title("Average order value by season"); _money(axes[1], "y")
    axes[1].set_ylim(0, 72)
    for i, v in enumerate(t["aov"]): axes[1].text(i, v, f"${v:.2f}", ha="center", va="bottom", fontsize=9)
    return _save(fig, "07_seasonality")


def fig_segments(df):
    t = kpis.summarize(df, "customer_segment").set_index("customer_segment").loc[config.SEGMENT_ORDER].reset_index()
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    axes[0].bar(t["customer_segment"], t["orders"], color=NAVY); axes[0].set_title("Customers by segment")
    axes[1].bar(t["customer_segment"], t["revenue_share_pct"], color=TEAL); axes[1].set_title("Revenue share (%)")
    axes[2].bar(t["customer_segment"], t["aov"], color=ORANGE); axes[2].set_title("Average order value"); _money(axes[2], "y")
    for ax, col in zip(axes, ["orders", "revenue_share_pct", "aov"]):
        for i, v in enumerate(t[col]): ax.text(i, v, f"{v:,.1f}" if col != "orders" else f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
    return _save(fig, "08_customer_segments")


def fig_demographics(df):
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    a = kpis.summarize(df, "age_group").set_index("age_group").loc[config.AGE_GROUP_LABELS].reset_index()
    axes[0].bar(a["age_group"], a["revenue_share_pct"], color=NAVY); axes[0].set_title("Revenue share by age group (%)")
    g = kpis.summarize(df, "gender")
    axes[1].bar(g["gender"], g["revenue"], color=[TEAL, ORANGE]); axes[1].set_title("Revenue by gender"); _money(axes[1], "y")
    sns.histplot(df["age"], bins=26, color=NAVY, ax=axes[2]); axes[2].set_title("Customer age distribution")
    plt.setp(axes[0].get_xticklabels(), rotation=15)
    return _save(fig, "09_demographics")


def fig_discount(df):
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    stat = []
    for k, g in df.groupby("discount_applied")["purchase_amount"]:
        h = stats.t.ppf(0.975, len(g) - 1) * g.std() / np.sqrt(len(g)); stat.append((k, g.mean(), h))
    axes[0].bar([f"Discount: {k}" for k, _, _ in stat], [m for _, m, _ in stat], yerr=[h for _, _, h in stat], color=[GREY, TEAL], capsize=5)
    axes[0].set_ylim(0, 72); axes[0].set_title("Avg order value (95% CI)"); _money(axes[0], "y")
    d = kpis.discount_by_dimension(df, "item_purchased").sort_values("discount_rate_pct")
    axes[1].barh(d["item_purchased"], d["discount_rate_pct"], color=NAVY)
    axes[1].axvline(100 * df["is_discounted"].mean(), color=ORANGE, ls="--"); axes[1].set_title("Discount rate by product (%)")
    axes[1].tick_params(axis="y", labelsize=7); _hgrid(axes[1])
    c = kpis.discount_by_dimension(df, "category")
    x = np.arange(len(c)); w = 0.38
    axes[2].bar(x - w / 2, c["aov_full_price"], w, color=GREY, label="Full price"); axes[2].bar(x + w / 2, c["aov_discounted"], w, color=TEAL, label="Discounted")
    axes[2].set_xticks(x); axes[2].set_xticklabels(c["category"], rotation=15); axes[2].set_ylim(0, 72); axes[2].legend(); axes[2].set_title("Avg order value by category"); _money(axes[2], "y")
    return _save(fig, "10_discount_impact")


def fig_subscription(df):
    ct = pd.crosstab(df["subscription_status"], df["discount_applied"])
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ct.plot(kind="bar", stacked=True, color=[GREY, TEAL], ax=ax, rot=0)
    ax.set_xlabel("Subscribed?"); ax.set_ylabel("Orders"); ax.set_title("Discount applied by subscription status")
    for i, (_, r) in enumerate(ct.iterrows()):
        ax.text(i, r.sum(), f"{100 * r['Yes'] / r.sum():.0f}% discounted", ha="center", va="bottom", fontsize=9)
    ax.legend(title="Discount applied"); ax.set_ylim(0, ct.sum(axis=1).max() * 1.12)
    return _save(fig, "11_subscription_vs_discount")


def fig_ratings(df):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    sns.histplot(df["review_rating"], bins=26, color=NAVY, ax=axes[0]); axes[0].set_title("Review rating distribution")
    axes[0].axvline(df["review_rating"].mean(), color=ORANGE, ls="--")
    sns.boxplot(data=df, x="category", y="review_rating", color=TEAL, ax=axes[1]); axes[1].set_title("Review rating by category")
    return _save(fig, "12_review_ratings")


def fig_order_value(df):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    sns.histplot(df["purchase_amount"], bins=40, color=NAVY, ax=axes[0]); axes[0].set_title("Order value distribution"); _money(axes[0])
    axes[0].axvline(df["purchase_amount"].mean(), color=ORANGE, ls="--", label="mean"); axes[0].legend()
    sns.boxplot(data=df, x="category", y="purchase_amount", color=TEAL, ax=axes[1]); axes[1].set_title("Order value by category"); _money(axes[1], "y")
    return _save(fig, "13_order_value_distribution")


def fig_correlation(df):
    num = df[["age", "purchase_amount", "review_rating", "previous_purchases", "purchase_frequency_days", "is_discounted", "is_subscriber"]]
    fig, ax = plt.subplots(figsize=(6.5, 5))
    sns.heatmap(num.corr(), annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax, cbar_kws={"shrink": 0.8})
    ax.set_title("Correlation of numeric features")
    return _save(fig, "14_correlation_heatmap")


def fig_executive(df):
    o = kpis.overview(df)
    fig = plt.figure(figsize=(14, 8))
    gs = fig.add_gridspec(3, 4, height_ratios=[0.55, 1, 1], hspace=0.7, wspace=0.45)
    cards = [("Total revenue", f"${o['total_revenue']:,}"), ("Orders", f"{o['orders']:,}"), ("Avg order value", f"${o['average_order_value']:.2f}"),
             ("Avg rating", f"{o['avg_review_rating']:.2f} / 5")]
    for i, (k, v) in enumerate(cards):
        ax = fig.add_subplot(gs[0, i]); ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, color=NAVY, transform=ax.transAxes))
        ax.text(0.5, 0.62, v, color="white", ha="center", va="center", fontsize=20, fontweight="bold", transform=ax.transAxes)
        ax.text(0.5, 0.22, k, color="#C9D3E3", ha="center", va="center", fontsize=10, transform=ax.transAxes)
    c = kpis.summarize(df, "category"); ax = fig.add_subplot(gs[1, 0:2]); ax.bar(c["category"], c["revenue"], color=NAVY); ax.set_title("Revenue by category"); _money(ax, "y")
    r = kpis.region_table(df, "region"); ax = fig.add_subplot(gs[1, 2]); ax.bar(r["region"], r["revenue_per_state"], color=TEAL); ax.set_title("Revenue per state"); _money(ax, "y"); plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    s = kpis.summarize(df, "customer_segment").set_index("customer_segment").loc[config.SEGMENT_ORDER]; ax = fig.add_subplot(gs[1, 3]); ax.pie(s["revenue"], colors=[NAVY, TEAL, ORANGE], startangle=90, wedgeprops={"width": 0.45}); ax.legend([f"{i} {100*v/s.revenue.sum():.0f}%" for i, v in zip(s.index, s.revenue)], loc="lower center", bbox_to_anchor=(0.5, -0.32), fontsize=8, frameon=False); ax.set_title("Revenue by segment")
    top, _ = kpis.top_bottom_products(df, 5); ax = fig.add_subplot(gs[2, 0:2]); ax.barh(top["item_purchased"][::-1], top["revenue"][::-1], color=TEAL); ax.set_title("Top 5 products"); _money(ax); _hgrid(ax)
    se = kpis.summarize(df, "season").set_index("season").loc[config.SEASON_ORDER]; ax = fig.add_subplot(gs[2, 2]); ax.bar(se.index, se["revenue"], color=NAVY); ax.set_title("Revenue by season"); _money(ax, "y"); ax.tick_params(axis="x", labelsize=6.5)
    d = kpis.summarize(df, "discount_applied"); ax = fig.add_subplot(gs[2, 3]); ax.bar(["Full price", "Discounted"], d.set_index("discount_applied").loc[["No", "Yes"], "aov"], color=[GREY, ORANGE]); ax.set_ylim(0, 72); ax.set_title("AOV: full vs discounted", fontsize=10); _money(ax, "y")
    for a in fig.axes[4:]: a.tick_params(axis="x", labelsize=8)
    fig.suptitle("BehavioPredict - Executive overview (Python/Matplotlib preview, not the Power BI report)", fontsize=13, fontweight="bold", y=0.99)
    return _save(fig, "00_executive_overview")


ALL = [fig_executive, fig_category, fig_top_bottom, fig_pareto, fig_region, fig_states, fig_state_aov_ci, fig_season,
       fig_segments, fig_demographics, fig_discount, fig_subscription, fig_ratings, fig_order_value, fig_correlation]


def generate_all(df: pd.DataFrame) -> list[str]:
    return [f(df) for f in ALL]
