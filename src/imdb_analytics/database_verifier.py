import os
import duckdb

from imdb_analytics.database_builder import DB_PATH


def rowCounts() -> dict[str, int]:
    """ Function to count rows of every table in the db; read-only """
    conn = duckdb.connect(DB_PATH, read_only=True)
    try:
        tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {table: conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] for table in tables}
    finally:
        conn.close()

def report(counts: dict[str, int], dbSize: int) -> str:
    """ Markdown report about the database """
    lines = ["## IMDB database", "", "| table | rows |", "|---|---:|"]
    lines += [f"| {table} | {rows:,} " for table, rows in counts.items()]
    lines += ["", f"Database size: {dbSize / 1e9:.2f} GB"]
    return "\n".join(lines)

def main() -> None:
    if not os.path.exists(DB_PATH):
        raise SystemExit(f"No database found at {DB_PATH}")
    
    counts = rowCounts()
    log = report(counts, os.path.getsize(DB_PATH))

    empty = [t for t, n in counts.items() if n==0]
    if empty:
        raise SystemExit(f"Empty tables: {', '.join(empty)}")
    print(log)

if __name__ == "__main__":
    main()