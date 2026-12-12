"""Load, standardise and clean the raw customer shopping dataset.

Raw data (data/raw) is never modified; cleaned output goes to data/processed.
"""
from __future__ import annotations

import re

import pandas as pd

from . import config


def load_raw(path=config.RAW_CSV) -> pd.DataFrame:
    # utf-8-sig strips the BOM that the source file starts with
    return pd.read_csv(path, encoding="utf-8-sig")


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.rename(columns=config.COLUMN_RENAMES)
    out.columns = [re.sub(r"\s+", "_", c.strip().lower()) for c in out.columns]
    return out


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return (clean_df, cleaning_log). Each step records what it changed."""
    log: dict = {"rows_in": len(raw)}
    df = standardize_columns(raw)

    # 1. trim whitespace in text columns
    text_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    for c in text_cols:
        df[c] = df[c].astype("string").str.strip().astype("object")

    # 2. exact duplicates
    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    log["exact_duplicates_removed"] = before - len(df)

    # 3. redundant column: promo_code_used identical to discount_applied
    if "promo_code_used" in df.columns:
        if (df["promo_code_used"] == df["discount_applied"]).all():
            df = df.drop(columns="promo_code_used")
            log["dropped_columns"] = ["promo_code_used (identical to discount_applied)"]
        else:
            log["dropped_columns"] = []

    # 4. missing review ratings -> category median (original notebook logic), flagged
    df["review_rating_imputed"] = df["review_rating"].isna()
    medians = df.groupby("category")["review_rating"].transform("median")
    df["review_rating"] = df["review_rating"].fillna(medians)
    log["review_rating_imputed_rows"] = int(df["review_rating_imputed"].sum())
    log["review_rating_remaining_missing"] = int(df["review_rating"].isna().sum())

    log["rows_out"] = len(df)
    return df, log
