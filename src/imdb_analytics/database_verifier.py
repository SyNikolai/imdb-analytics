import os
import duckdb

from imdb_analytics.database_builder import DB_PATH

SCHEMAS = ("raw", "staging", "marts")

def rowCounts() -> dict[str, int]:
    """ Function to count rows of every table in the duckdb warehouse, schema by schema; read-only """

    conn = duckdb.connect(DB_PATH, read_only=True)

    try:
        tables = conn.execute("""
            SELECT table_schema || '.' || table_name
            FROM information_schema.tables
            WHERE table_schema IN ('raw', 'staging', 'marts')
            ORDER BY array_position(['raw', 'staging', 'marts'], table_schema), table_name """).fetchall()

        return {table: conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for (table,) in tables}
    finally:
        conn.close()

def missingSchemas(counts: dict[str, int]) -> list[str]:
    """ In case of a schema with no tables """
    present = {table.split(".")[0] for table in counts}
    return [s for s in SCHEMAS if s not in present]

def report(counts: dict[str, int], dbSize: int) -> str:
    """ Markdown report about the warehouse """
    lines = ["## IMDb warehouse", "", "|       table        |       rows         |", "|--------------------|--------------------|"]
    lines += [f"| {table} | {rows:,} " for table, rows in counts.items()]
    lines += ["", f"Database size: {dbSize / 1e9:.2f} GB"]
    return "\n".join(lines)

def main() -> None:
    if not os.path.exists(DB_PATH):
        raise SystemExit(f"No database found at {DB_PATH}")
    
    counts = rowCounts()
    print(report(counts, os.path.getsize(DB_PATH)))

    issues = []

    if missing:= missingSchemas(counts):
        issues.append(f"schemas with no tables: {', '.join(missing)}")

    if empty:= [t for t, n in counts.items() if n==0]:
        issues.append(f"empty tables: {', '.join(empty)}")
    
    if issues:
        raise SystemExit("Verification failed: " + "; ".join(issues))
    print("\nVerification successful.")

if __name__ == "__main__":
    main()