"""The warehouse as a whole: every layer has tables and no table is empty."""
import pytest

from imdb_analytics.database_builder import SCHEMAS
from imdb_analytics.database_report import rowCounts


@pytest.mark.parametrize("schema", SCHEMAS)
def test_layer_has_tables(scalar, schema):
    assert scalar(f"SELECT COUNT(*) FROM duckdb_tables() WHERE schema_name = '{schema}'") > 0


def test_no_table_is_empty(connection):
    empty_tables = [table for table, rows in rowCounts(connection).items() if rows == 0]
    assert not empty_tables, f"empty tables: {', '.join(empty_tables)}"