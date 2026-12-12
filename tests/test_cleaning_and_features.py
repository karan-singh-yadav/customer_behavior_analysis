import pandas as pd
import pytest

from behaviopredict import cleaning, config, features, quality


def test_raw_shape_and_bom_handled(raw):
    assert raw.shape == (3900, 18)
    assert "Customer ID" in raw.columns  # BOM stripped


def test_clean_preserves_rows_and_revenue(raw, df):
    assert len(df) == len(raw)
    assert df["purchase_amount"].sum() == raw["Purchase Amount (USD)"].sum()
    assert df["customer_id"].is_unique


def test_rating_imputation_flagged_and_complete(raw, df):
    assert df["review_rating"].isna().sum() == 0
    assert df["review_rating_imputed"].sum() == raw["Review Rating"].isna().sum() == 37
    # imputed value equals the category median of observed ratings
    med = raw.groupby("Category")["Review Rating"].median()
    imp = df[df["review_rating_imputed"]]
    assert (imp["review_rating"].values == imp["category"].map(med).values).all()
    # observed ratings untouched
    obs = df[~df["review_rating_imputed"]]
    assert (obs["review_rating"].values == raw.loc[~raw["Review Rating"].isna(), "Review Rating"].values).all()


def test_promo_code_dropped_because_identical(df):
    assert "promo_code_used" not in df.columns


def test_age_groups_match_original_qcut(df):
    q = pd.qcut(df["age"], q=4, labels=config.AGE_GROUP_LABELS).astype(str)
    assert (q == df["age_group"]).all()


def test_segment_rule():
    d = pd.DataFrame({"previous_purchases": [1, 2, 10, 11, 50]})
    d = d.assign(age=30, frequency_of_purchases="Weekly", location="Ohio", purchase_amount=50,
                 review_rating=4.0, discount_applied="No", subscription_status="No")
    out = features.add_features(d)
    assert out["customer_segment"].tolist() == ["New", "Returning", "Returning", "Loyal", "Loyal"]


def test_region_mapping_complete(df):
    assert df["region"].notna().all() and df["division"].notna().all()
    assert set(df["region"]) == {"Northeast", "Midwest", "South", "West"}
    assert df.groupby("location")["region"].nunique().max() == 1


def test_validation_checks_all_pass(df):
    res = quality.validate(df, "processed")
    hard = res[~res["check"].str.startswith("info_")]
    assert hard["passed"].all(), hard[~hard["passed"]]


def test_validation_catches_bad_data(df):
    bad = df.copy()
    bad.loc[0, "purchase_amount"] = -5
    bad.loc[1, "customer_id"] = bad.loc[2, "customer_id"]
    res = quality.validate(bad, "bad").set_index("check")
    assert not res.loc["purchase_amount_positive", "passed"]
    assert not res.loc["customer_id_present_and_unique", "passed"]


def test_duplicate_detection():
    d = pd.DataFrame({"customer_id": [1, 1, 2], "x": [1, 1, 3]})
    r = quality.duplicates(d)
    assert r["exact_duplicate_rows"] == 1 and r["duplicate_keys"] == 1


def test_no_credentials_in_repo():
    import pathlib, re
    pat = re.compile(r"password\s*=\s*[\"'][^\"']+[\"']", re.I)
    for p in list(config.ROOT.glob("**/*.py")) + list(config.ROOT.glob("**/*.ipynb")):
        if ".pgdata" in str(p) or "tests" in p.parts:
            continue
        assert not pat.search(p.read_text(encoding="utf-8", errors="ignore")), f"hardcoded password in {p}"
