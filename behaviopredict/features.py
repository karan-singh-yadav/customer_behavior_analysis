"""Feature engineering. Only uses fields present in the source data."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def add_features(df: pd.DataFrame, state_region: pd.DataFrame | None = None) -> pd.DataFrame:
    out = df.copy()
    if state_region is None:
        state_region = pd.read_csv(config.STATE_REGION_CSV)

    # Age group: fixed bins matching the quartiles of the delivered data
    # (replaces the original pd.qcut so results do not drift if data is refreshed).
    out["age_group"] = pd.cut(
        out["age"], bins=config.AGE_BIN_EDGES, labels=config.AGE_GROUP_LABELS, right=True
    ).astype(str)

    out["purchase_frequency_days"] = out["frequency_of_purchases"].map(config.FREQUENCY_DAYS)

    # Customer lifecycle segment from previous purchases (original SQL Q7 rule)
    out["customer_segment"] = np.select(
        [out["previous_purchases"] <= 1, out["previous_purchases"].between(2, 10)],
        ["New", "Returning"],
        default="Loyal",
    )

    out = out.merge(state_region, how="left", left_on="location", right_on="state").drop(columns="state")

    out["spend_band"] = np.select(
        [out["purchase_amount"] <= 40, out["purchase_amount"] <= 70],
        config.SPEND_BAND_ORDER[:2],
        default=config.SPEND_BAND_ORDER[2],
    )
    out["rating_band"] = np.select(
        [out["review_rating"] < 3.5, out["review_rating"] < 4.5],
        config.RATING_BAND_ORDER[:2],
        default=config.RATING_BAND_ORDER[2],
    )

    out["is_discounted"] = (out["discount_applied"] == "Yes").astype(int)
    out["is_subscriber"] = (out["subscription_status"] == "Yes").astype(int)

    # ASSUMPTION-BASED, indicative only: the single observed ticket repeated at the
    # customer's *stated* purchase frequency. Not observed annual revenue.
    out["purchases_per_year_stated"] = (365 / out["purchase_frequency_days"]).round(2)
    out["indicative_annual_spend"] = (
        out["purchase_amount"] * 365 / out["purchase_frequency_days"]
    ).round(2)
    return out
