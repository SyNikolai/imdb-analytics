"""The graph marts: clean edges, only the chosen title types, contiguous vertex ids, a valid layout."""
import pytest

from imdb_analytics.database_builder import TITLE_TYPES

# IMDb credits sometimes point to people missing from name_basics; allow a small share
MAX_MISSING_NAME_SHARE = 0.01


def test_no_duplicate_credits(scalar):
    assert scalar("""
        SELECT COUNT(*) FROM (
            SELECT nid, tid FROM marts.individual_project GROUP BY ALL HAVING COUNT(*) > 1
        )""") == 0


def test_only_chosen_title_types(scalar):
    assert scalar(f"""
        SELECT COUNT(*) FROM marts.individual_project
        JOIN staging.title_basics USING (tid)
        WHERE titleType NOT IN ({TITLE_TYPES})""") == 0


def test_every_credit_has_a_title(scalar):
    assert scalar("SELECT COUNT(*) FROM marts.individual_project ANTI JOIN staging.title_basics USING (tid)") == 0


def test_almost_every_credit_has_a_name(scalar):
    missing = scalar("SELECT COUNT(*) FROM marts.individual_project ANTI JOIN staging.name_basics USING (nid)")
    total = scalar("SELECT COUNT(*) FROM marts.individual_project")
    assert missing / total <= MAX_MISSING_NAME_SHARE, f"{missing:,} of {total:,} credits have no name"


def test_vertex_ids_are_contiguous(scalar):
    assert scalar("""
        SELECT MIN(vid) = 0 AND MAX(vid) = COUNT(*) - 1 AND COUNT(DISTINCT vid) = COUNT(*)
        FROM marts.vertices""")


def test_individuals_come_before_projects(scalar):
    assert scalar("""
        SELECT MAX(vid) FILTER (kind = 'individual') < MIN(vid) FILTER (kind = 'project')
        FROM marts.vertices""")


def test_vertices_match_credits(scalar):
    assert scalar("SELECT COUNT(*) FROM marts.vertices WHERE kind = 'individual'") == \
           scalar("SELECT COUNT(DISTINCT nid) FROM marts.individual_project")
    assert scalar("SELECT COUNT(*) FROM marts.vertices WHERE kind = 'project'") == \
           scalar("SELECT COUNT(DISTINCT tid) FROM marts.individual_project")


def test_layout_is_valid(scalar):
    if not scalar("SELECT COUNT(*) FROM duckdb_tables() WHERE schema_name = 'marts' AND table_name = 'layout'"):
        pytest.skip("No layout yet. Run `make layout` first.")
    assert scalar("""
        SELECT COUNT(*) FROM marts.layout
        WHERE x IS NULL OR y IS NULL OR NOT isfinite(x) OR NOT isfinite(y)""") == 0
    assert scalar("SELECT COUNT(*) - COUNT(DISTINCT vid) FROM marts.layout") == 0
    assert scalar("SELECT COUNT(*) FROM marts.layout ANTI JOIN marts.vertices USING (vid)") == 0