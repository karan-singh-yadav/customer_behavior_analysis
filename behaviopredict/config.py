"""Central configuration: paths, constants and database settings."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_REFERENCE = ROOT / "data" / "reference"
POWERBI_EXPORTS = DATA_PROCESSED / "powerbi"
SQL_DIR = ROOT / "sql"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
TABLES = REPORTS / "tables"
SQL_RESULTS = REPORTS / "sql_results"

RAW_CSV = DATA_RAW / "customer_shopping_behavior.csv"
CLEAN_CSV = DATA_PROCESSED / "customer_behavior_clean.csv"
STATE_REGION_CSV = DATA_REFERENCE / "us_state_regions.csv"

# Raw header -> analysis-ready snake_case name (the original notebook's renames)
COLUMN_RENAMES = {
    "Purchase Amount (USD)": "purchase_amount",
}

# Stated purchase frequency -> days between purchases (carried over from the
# original notebook). NOTE: the source uses overlapping labels ("Fortnightly" and
# "Bi-Weekly"; "Quarterly" and "Every 3 Months"). They are mapped to the same
# interval. "Bi-Weekly" can be read as twice a week, but the original analysis
# treated it as every 14 days and that is kept.
FREQUENCY_DAYS = {
    "Weekly": 7,
    "Fortnightly": 14,
    "Bi-Weekly": 14,
    "Monthly": 30,
    "Quarterly": 90,
    "Every 3 Months": 90,
    "Annually": 365,
}

# Customer lifecycle segments (same rule as the original SQL Q7)
SEGMENT_ORDER = ["New", "Returning", "Loyal"]
AGE_GROUP_LABELS = ["Young Adult", "Adult", "Middle-aged", "Senior"]
# Upper bounds are the quartile edges of the delivered dataset (31, 44, 57).
AGE_BIN_EDGES = [0, 31, 44, 57, 200]

SPEND_BAND_ORDER = ["Low (<=40)", "Medium (41-70)", "High (>70)"]
RATING_BAND_ORDER = ["Low (<3.5)", "Medium (3.5-4.4)", "High (>=4.5)"]
SEASON_ORDER = ["Spring", "Summer", "Fall", "Winter"]

PRIMARY_KEY = "customer_id"


def database_url() -> str | None:
    """Build the SQLAlchemy URL from environment variables. Never hardcode secrets."""
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    if not os.getenv("PGPASSWORD") and not os.getenv("PGHOST"):
        return None
    from urllib.parse import quote_plus

    user = os.getenv("PGUSER", "postgres")
    pwd = quote_plus(os.getenv("PGPASSWORD", ""))
    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "5432")
    db = os.getenv("PGDATABASE", "customer_behavior")
    return f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}"
