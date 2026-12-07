"""Check the warehouse: every layer has tables, and no table is empty."""
import duckdb

from imdb_analytics.database_builder import SCHEMAS
from imdb_analytics.paths import DB_PATH


def rowCounts() -> dict[str, int]:
    """Rows of every table, in pipeline order (raw, staging, marts); read-only."""
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        tables = connection.execute("""
            SELECT schema_name || '.' || table_name
            FROM duckdb_tables()
            WHERE schema_name IN ('raw', 'staging', 'marts')
            ORDER BY array_position(['raw', 'staging', 'marts'], schema_name), table_name
        """).fetchall()
        return {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for (table,) in tables}


def report(counts: dict[str, int]) -> str:
    """Markdown report, shown in the terminal and on the CI summary page."""
    lines = ["## IMDb warehouse", "", "| table | rows |", "|---|---:|"]
    lines += [f"| {table} | {rows:,} |" for table, rows in counts.items()]
    lines += ["", f"Database size: {DB_PATH.stat().st_size / 1e9:.2f} GB"]
    return "\n".join(lines)


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"No database found at {DB_PATH}")

    counts = rowCounts()
    print(report(counts))

    issues = []
    present_schemas = {table.split(".")[0] for table in counts}
    if missing := [schema for schema in SCHEMAS if schema not in present_schemas]:
        issues.append(f"schemas with no tables: {', '.join(missing)}")
    if empty := [table for table, rows in counts.items() if rows == 0]:
        issues.append(f"empty tables: {', '.join(empty)}")

    if issues:
        raise SystemExit("Verification failed: " + "; ".join(issues))
    print("\nVerification successful.")


if __name__ == "__main__":
    main()