"""The warehouse as a whole: every layer has tables and no table is empty."""
import pytest


@pytest.mark.parametrize("schema", ["raw", "staging"])
def test_layer_has_tables(scalar, schema):
    assert scalar(f"SELECT COUNT(*) FROM duckdb_tables() WHERE schema_name = '{schema}'") > 0


def test_no_table_is_empty(connection):
    tables = connection.execute("""
        SELECT schema_name || '.' || table_name FROM duckdb_tables() WHERE schema_name IN ('raw', 'staging')
    """).fetchall()
    empty_tables = [table for (table,) in tables
                    if connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0]
    assert not empty_tables, f"empty tables: {', '.join(empty_tables)}"