"""Show the row count of every warehouse table: a table in the terminal, Markdown on the CI summary page."""
import os

import duckdb
from rich.table import Table

from imdb_analytics.paths import DB_PATH
from imdb_analytics.terminal import console, formatSize

LAYER_COLOURS = {"raw": "yellow", "staging": "cyan", "marts": "green"}


def rowCounts(connection: duckdb.DuckDBPyConnection) -> dict[str, int]:
    """Rows of every table, in pipeline order (raw, staging, marts)."""
    tables = connection.execute("""
        SELECT schema_name || '.' || table_name FROM duckdb_tables()
        WHERE schema_name IN ('raw', 'staging', 'marts')
        ORDER BY array_position(['raw', 'staging', 'marts'], schema_name), table_name
    """).fetchall()
    return {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for (table,) in tables}


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"No database found at {DB_PATH}. Run `make build` first.")
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        counts = rowCounts(connection)
    database_size = formatSize(DB_PATH.stat().st_size)

    table = Table(title="IMDb warehouse", title_style="bold", caption=f"database size {database_size}")
    for column, justify in (("layer", "left"), ("table", "left"), ("rows", "right")):
        table.add_column(column, justify=justify)
    previous_layer = None
    for full_name, rows in counts.items():
        layer, table_name = full_name.split(".")
        if previous_layer and layer != previous_layer:
            table.add_section()
        table.add_row(f"[{LAYER_COLOURS[layer]}]{layer}[/]" if layer != previous_layer else "", table_name, f"{rows:,}")
        previous_layer = layer
    console.print(table)

    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):          # set only inside GitHub Actions
        markdown_rows = [f"| {name} | {rows:,} |" for name, rows in counts.items()]
        with open(summary_path, "a") as summary:
            summary.write("\n".join(["## IMDb warehouse", "", "| table | rows |", "|---|---:|", *markdown_rows,
                                     "", f"Database size: {database_size}", ""]))


if __name__ == "__main__":
    main()