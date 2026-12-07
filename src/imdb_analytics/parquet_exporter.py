"""Export every marts table to Parquet, so other tools can read the results without DuckDB."""
import duckdb

from imdb_analytics.paths import DB_PATH, PARQUET_DIR


def martsTables(connection: duckdb.DuckDBPyConnection) -> list[str]:
    return [table for (table,) in connection.execute("""
        SELECT table_name FROM duckdb_tables() WHERE schema_name = 'marts' ORDER BY table_name
    """).fetchall()]


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"No database found at {DB_PATH}. Run `make build` first.")

    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        tables = martsTables(connection)
        if not tables:
            raise SystemExit("No marts tables found. Run `make build` first.")
        for table in tables:
            path = PARQUET_DIR / f"{table}.parquet"
            connection.execute(f"COPY marts.{table} TO '{path}' (FORMAT parquet, COMPRESSION zstd)")
            print(f"{table:<20} {path.stat().st_size / 1e6:>8,.1f} MB")

    print(f"Done: {PARQUET_DIR}")


if __name__ == "__main__":
    main()