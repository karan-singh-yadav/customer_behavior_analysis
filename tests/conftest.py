import pytest

from behaviopredict import cleaning, features


@pytest.fixture(scope="session")
def raw():
    return cleaning.load_raw()


@pytest.fixture(scope="session")
def df(raw):
    clean, _ = cleaning.clean(raw)
    return features.add_features(clean)


@pytest.fixture(scope="session")
def pg_engine(tmp_path_factory):
    """Real PostgreSQL: DATABASE_URL if set, else embedded pgserver, else skip."""
    from behaviopredict import config, db

    url = config.database_url()
    try:
        ctx = db.connect(url=url) if url else db.connect(embedded=True, data_dir=tmp_path_factory.mktemp("pg"))
        engine = ctx.__enter__()
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"PostgreSQL unavailable: {exc}")
    yield engine
    ctx.__exit__(None, None, None)
