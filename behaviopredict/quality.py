"""Data profiling, missing-value analysis, duplicate detection and validation."""
from __future__ import annotations

import pandas as pd

from . import config


def profile(df: pd.DataFrame) -> pd.DataFrame:
    """Column-level profile: dtype, nulls, cardinality and basic stats."""
    rows = []
    for col in df.columns:
        s = df[col]
        row = {
            "column": col,
            "dtype": str(s.dtype),
            "non_null": int(s.notna().sum()),
            "missing": int(s.isna().sum()),
            "missing_pct": round(100 * s.isna().mean(), 2),
            "unique": int(s.nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            row.update(min=s.min(), mean=round(s.mean(), 3), median=s.median(), max=s.max())
        else:
            top = s.value_counts().head(1)
            row["top_value"] = f"{top.index[0]} ({top.iloc[0]})" if len(top) else ""
        rows.append(row)
    return pd.DataFrame(rows)


def missing_values(df: pd.DataFrame) -> pd.DataFrame:
    m = df.isna().sum().rename("missing").to_frame()
    m["missing_pct"] = (100 * m["missing"] / len(df)).round(2)
    return m[m["missing"] > 0].reset_index(names="column")


def duplicates(df: pd.DataFrame, key: str = config.PRIMARY_KEY) -> dict:
    """Exact-row duplicates, duplicated keys, and duplicates ignoring the key."""
    others = [c for c in df.columns if c != key]
    return {
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "duplicate_keys": int(df[key].duplicated().sum()) if key in df else None,
        "duplicate_rows_ignoring_key": int(df.duplicated(subset=others).sum()),
    }


def validate(df: pd.DataFrame, stage: str) -> pd.DataFrame:
    """Run business-rule checks. Returns one row per check (never raises)."""
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, bool(ok), detail))

    add("dataset_not_empty", len(df) > 0, f"{len(df)} rows")
    add("customer_id_present_and_unique",
        df["customer_id"].notna().all() and df["customer_id"].is_unique,
        f"{df['customer_id'].nunique()} unique ids")
    no_null_cols = [c for c in df.columns if c not in ("review_rating",)]
    nulls = df[no_null_cols].isna().sum()
    add("no_missing_values_outside_review_rating", nulls.sum() == 0,
        "ok" if nulls.sum() == 0 else nulls[nulls > 0].to_dict().__repr__())
    add("age_in_plausible_range_0_120", df["age"].between(0, 120).all(),
        f"min={df['age'].min()} max={df['age'].max()}")
    add("purchase_amount_positive", (df["purchase_amount"] > 0).all(),
        f"min={df['purchase_amount'].min()} max={df['purchase_amount'].max()}")
    add("previous_purchases_non_negative", (df["previous_purchases"] >= 0).all(),
        f"min={df['previous_purchases'].min()}")
    rr = df["review_rating"].dropna()
    add("review_rating_between_1_and_5", rr.between(1, 5).all(),
        f"min={rr.min()} max={rr.max()}")
    for col in ("subscription_status", "discount_applied"):
        add(f"{col}_is_Yes_or_No", df[col].isin(["Yes", "No"]).all())
    add("gender_values_known", df["gender"].isin(["Male", "Female"]).all(),
        str(sorted(df["gender"].unique())))
    n_cat = df.groupby("item_purchased")["category"].nunique().max()
    add("each_item_maps_to_exactly_one_category", n_cat == 1, f"max categories per item={n_cat}")
    ref = pd.read_csv(config.STATE_REGION_CSV)
    unknown = sorted(set(df["location"]) - set(ref["state"]))
    add("all_locations_exist_in_state_region_reference", not unknown,
        "ok" if not unknown else f"unmapped: {unknown}")
    unknown_f = sorted(set(df["frequency_of_purchases"]) - set(config.FREQUENCY_DAYS))
    add("all_purchase_frequencies_mapped", not unknown_f,
        "ok" if not unknown_f else f"unmapped: {unknown_f}")
    d = duplicates(df)
    add("no_exact_duplicate_rows", d["exact_duplicate_rows"] == 0, str(d))
    if "promo_code_used" in df.columns:
        same = (df["promo_code_used"] == df["discount_applied"]).all()
        add("info_promo_code_used_identical_to_discount_applied", same,
            "redundant column (dropped during cleaning)" if same else "columns differ - keep both")
    out = pd.DataFrame(checks, columns=["check", "passed", "detail"])
    out.insert(0, "stage", stage)
    return out
