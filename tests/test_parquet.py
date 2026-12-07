"""Every Parquet export has exactly the rows of its marts table."""
import pytest

from imdb_analytics.paths import PARQUET_DIR


@pytest.mark.parametrize("path", sorted(PARQUET_DIR.glob("*.parquet")), ids=lambda path: path.stem)
def test_parquet_matches_table(scalar, path):
    assert scalar(f"SELECT COUNT(*) FROM '{path}'") == scalar(f"SELECT COUNT(*) FROM marts.{path.stem}")