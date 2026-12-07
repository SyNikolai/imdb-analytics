"""Shared fixtures: one read-only connection to the warehouse for the whole test run."""
import duckdb
import pytest

from imdb_analytics.paths import DB_PATH


@pytest.fixture(scope="session")
def connection():
    if not DB_PATH.exists():
        pytest.skip(f"No warehouse at {DB_PATH}. Run `make build` first.")
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        yield connection


@pytest.fixture(scope="session")
def scalar(connection):
    """Run a query that returns one value, and return that value."""
    return lambda query: connection.execute(query).fetchone()[0]