"""Staging keeps every raw row, loses no values while typing them, and has clean keys and believable values."""
import warnings

import pytest

# IMDb's own data-entry errors: tolerated in small numbers, but always reported
MAX_UNBELIEVABLE_ROWS = 100

PRIMARY_KEYS = {
    "title_basics": ["tid"],
    "name_basics": ["nid"],
    "title_ratings": ["tid"],
    "title_crew": ["tid"],
    "title_episode": ["tid"],
    "title_principals": ["tid", "ordering"],
    "title_akas": ["tid", "ordering"],
}

# columns cast from text with TRY_CAST, which turns anything unparsable into NULL without an error
TYPED_COLUMNS = [
    ("title_basics", "startYear"), ("title_basics", "endYear"), ("title_basics", "runtimeMinutes"),
    ("name_basics", "birthYear"), ("name_basics", "deathYear"),
    ("title_ratings", "averageRating"), ("title_ratings", "numVotes"),
    ("title_principals", "ordering"), ("title_principals", "nid"),
]

# each condition describes a broken row; none should match
UNBELIEVABLE_VALUES = [
    ("title_basics", "startYear NOT BETWEEN 1870 AND year(current_date) + 10"),
    ("title_basics", "endYear < startYear"),
    ("title_basics", "runtimeMinutes < 0"),
    ("title_ratings", "averageRating NOT BETWEEN 1 AND 10"),
    ("title_ratings", "numVotes < 0"),
    ("name_basics", "deathYear < birthYear"),
]


@pytest.mark.parametrize("table", PRIMARY_KEYS)
def test_staging_keeps_every_raw_row(scalar, table):
    assert scalar(f"SELECT COUNT(*) FROM staging.{table}") == scalar(f"SELECT COUNT(*) FROM raw.{table}")


@pytest.mark.parametrize(("table", "column"), TYPED_COLUMNS)
def test_typing_loses_no_values(scalar, table, column):
    raw_column = "nconst" if column == "nid" else column
    assert scalar(f"SELECT COUNT({column}) FROM staging.{table}") == scalar(f"SELECT COUNT({raw_column}) FROM raw.{table}")


@pytest.mark.parametrize(("table", "key_columns"), PRIMARY_KEYS.items())
def test_primary_key_has_no_nulls(scalar, table, key_columns):
    any_null = " OR ".join(f"{column} IS NULL" for column in key_columns)
    assert scalar(f"SELECT COUNT(*) FROM staging.{table} WHERE {any_null}") == 0


@pytest.mark.parametrize(("table", "key_columns"), PRIMARY_KEYS.items())
def test_primary_key_is_unique(scalar, table, key_columns):
    duplicated_keys = scalar(f"""
        SELECT COUNT(*) FROM (
            SELECT {', '.join(key_columns)} FROM staging.{table} GROUP BY ALL HAVING COUNT(*) > 1
        )""")
    assert duplicated_keys == 0


@pytest.mark.parametrize(("table", "broken_condition"), UNBELIEVABLE_VALUES)
def test_values_are_believable(scalar, table, broken_condition):
    broken_rows = scalar(f"SELECT COUNT(*) FROM staging.{table} WHERE {broken_condition}")
    if broken_rows:
        warnings.warn(f"{broken_rows:,} rows in staging.{table} where {broken_condition} (IMDb source data)")
    assert broken_rows <= MAX_UNBELIEVABLE_ROWS, f"{broken_rows:,} rows in staging.{table} where {broken_condition}"