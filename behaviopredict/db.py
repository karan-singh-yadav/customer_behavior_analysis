"""PostgreSQL stage: build schema, load cleaned data, run named SQL queries.

Connection comes from DATABASE_URL / PG* environment variables (see .env.example) or, with
`embedded=True`, from a throw-away PostgreSQL 16 server started via the `pgserver` package.
No credentials are stored in this repository.
"""
from __future__ import annotations

import re
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from . import config

FACT_COLUMNS = [
    "customer_id", "age", "gender", "item_purchased", "category", "purchase_amount", "location", "size",
    "color", "season", "review_rating", "review_rating_imputed", "subscription_status", "shipping_type",
    "discount_applied", "previous_purchases", "payment_method", "frequency_of_purchases", "age_group",
    "purchase_frequency_days",
]


@contextmanager
def connect(url: str | None = None, embedded: bool = False, data_dir: str | Path | None = None):
    """Yield a SQLAlchemy engine. With embedded=True a temporary local server is started."""
    server = None
    try:
        if embedded:
            import pgserver  # optional dependency

            import tempfile

            if data_dir is None:  # throw-away location outside the repository
                tmp = tempfile.mkdtemp(prefix="behaviopredict_pg_")
                data_dir = Path(tmp)
            server = pgserver.get_server(Path(data_dir), cleanup_mode="delete")
            url = server.get_uri().replace("postgresql://", "postgresql+psycopg2://", 1)
        url = url or config.database_url()
        if not url:
            raise RuntimeError(
                "No database configured. Set DATABASE_URL (or PG* variables) or pass --embedded."
            )
        engine = create_engine(url, future=True)
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        yield engine
        engine.dispose()
    finally:
        if server is not None:
            server.cleanup()


def run_script(engine: Engine, path: Path) -> None:
    """Execute a whole multi-statement DDL script (schema, views)."""
    sql = path.read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        with raw.cursor() as cur:
            cur.execute(sql)
        raw.commit()
    finally:
        raw.close()


def load_data(engine: Engine, df: pd.DataFrame) -> dict:
    """(Re)create schema + views and load dimensions and the fact table."""
    run_script(engine, config.SQL_DIR / "00_schema.sql")
    geo = pd.read_csv(config.STATE_REGION_CSV)
    prod = df[["item_purchased", "category"]].drop_duplicates().sort_values("item_purchased")
    fact = df[FACT_COLUMNS].copy()
    with engine.begin() as conn:
        geo.to_sql("dim_geography", conn, if_exists="append", index=False)
        prod.to_sql("dim_product", conn, if_exists="append", index=False)
        fact.to_sql("customer", conn, if_exists="append", index=False, method="multi", chunksize=500)
    run_script(engine, config.SQL_DIR / "01_views.sql")
    with engine.connect() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM customer")).scalar_one()
        rev = conn.execute(text("SELECT SUM(purchase_amount) FROM customer")).scalar_one()
    return {"rows_loaded": int(n), "revenue_loaded": float(rev)}


@dataclass
class NamedQuery:
    script: str
    name: str
    sql: str


_NAME = re.compile(r"^--\s*name:\s*(\S+)\s*$", re.M)


def parse_named_queries(path: Path) -> list[NamedQuery]:
    """Split a script into queries marked with `-- name: <id>`."""
    text_ = path.read_text(encoding="utf-8")
    matches = list(_NAME.finditer(text_))
    out = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text_)
        body = text_[m.end():end]
        body = "\n".join(l for l in body.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
        out.append(NamedQuery(path.stem, m.group(1), body))
    return out


def run_named_queries(engine: Engine, script_glob: str = "0[2-5]_*.sql", save: bool = True) -> dict[str, pd.DataFrame]:
    """Run every named query in the analytics scripts. Returns {'<script>__<name>': DataFrame}."""
    results: dict[str, pd.DataFrame] = {}
    if save:
        config.SQL_RESULTS.mkdir(parents=True, exist_ok=True)
        for old in config.SQL_RESULTS.glob("*.csv"):
            old.unlink()
    for path in sorted(config.SQL_DIR.glob(script_glob)):
        for q in parse_named_queries(path):
            with engine.connect() as conn:
                df = pd.read_sql_query(text(q.sql), conn)
            df = df.apply(lambda col: pd.to_numeric(col) if col.dtype == object and _is_decimal(col) else col)
            key = f"{q.script}__{q.name}"
            results[key] = df
            if save:
                df.to_csv(config.SQL_RESULTS / f"{key}.csv", index=False)
    return results


def _is_decimal(col: pd.Series) -> bool:
    from decimal import Decimal

    return len(col) > 0 and col.map(lambda v: isinstance(v, Decimal) or v is None).all()


def run_validation_checks(engine: Engine) -> pd.DataFrame:
    rows = []
    for q in parse_named_queries(config.SQL_DIR / "99_validation_checks.sql"):
        with engine.connect() as conn:
            r = conn.execute(text(q.sql)).one()
        rows.append({"check": r[0], "passed": bool(r[1]), "query": q.name})
    return pd.DataFrame(rows)
