"""Runs the real SQL against real PostgreSQL and reconciles with pandas."""
import pytest

from behaviopredict import db, kpis, reconcile


@pytest.fixture(scope="module")
def loaded(pg_engine, df):
    db.load_data(pg_engine, df)
    return pg_engine


def test_load_counts(loaded, df):
    from sqlalchemy import text
    with loaded.connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM customer")).scalar_one() == len(df)
        assert float(c.execute(text("SELECT SUM(purchase_amount) FROM customer")).scalar_one()) == df["purchase_amount"].sum()


def test_sql_validation_checks(loaded):
    res = db.run_validation_checks(loaded)
    assert len(res) >= 10 and res["passed"].all(), res[~res["passed"]]


def test_every_named_query_runs_and_returns_rows(loaded, tmp_path, monkeypatch):
    from behaviopredict import config
    monkeypatch.setattr(config, "SQL_RESULTS", tmp_path)
    res = db.run_named_queries(loaded, save=False)
    assert len(res) >= 40
    empty = [k for k, v in res.items() if len(v) == 0]
    # the only legitimately empty result would be a watchlist with no members
    assert not [k for k in empty if "high_revenue_low_rating" not in k], empty


def test_sql_matches_python(loaded, df):
    res = db.run_named_queries(loaded, save=False)
    rec = reconcile.reconcile(df, res)
    assert len(rec) > 60
    assert rec["passed"].all(), rec[~rec["passed"]]


def test_reconciliation_detects_tampering(loaded, df):
    """Negative control: a corrupted Python frame MUST fail reconciliation."""
    res = db.run_named_queries(loaded, save=False)
    tampered = df.copy()
    tampered.loc[tampered.index[0], "purchase_amount"] += 1
    rec = reconcile.reconcile(tampered, res)
    assert not rec["passed"].all()
    assert (~rec["passed"]).sum() >= 3
