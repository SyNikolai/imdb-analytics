"""Export every marts table to Parquet, so other tools can read the results without DuckDB."""
import duckdb

from imdb_analytics.paths import DB_PATH, PARQUET_DIR
from imdb_analytics.terminal import console, formatSize, stage


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"No database found at {DB_PATH}. Run `make build` first.")

    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        tables = [table for (table,) in connection.execute(
            "SELECT table_name FROM duckdb_tables() WHERE schema_name = 'marts' ORDER BY table_name").fetchall()]
        if not tables:
            raise SystemExit("No marts tables found. Run `make build` first.")
        for table in tables:
            path = PARQUET_DIR / f"{table}.parquet"
            with stage(f"marts.{table} → {path.name}") as result:
                connection.execute(f"COPY marts.{table} TO '{path}' (FORMAT parquet, COMPRESSION zstd)")
                result.detail = formatSize(path.stat().st_size)
    console.print(f"[bold green]Parquet files in[/] {PARQUET_DIR}")


if __name__ == "__main__":
    main()