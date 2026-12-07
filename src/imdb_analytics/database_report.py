"""Show the row count of every warehouse table: a table in the terminal, Markdown on the CI summary page."""
import os

import duckdb
from rich.console import Console
from rich.table import Table

from imdb_analytics.paths import DB_PATH

LAYER_COLOURS = {"raw": "yellow", "staging": "cyan", "marts": "green"}


def rowCounts(connection: duckdb.DuckDBPyConnection) -> dict[str, int]:
    """Rows of every table, in pipeline order (raw, staging, marts)."""
    tables = connection.execute("""
        SELECT schema_name || '.' || table_name
        FROM duckdb_tables()
        WHERE schema_name IN ('raw', 'staging', 'marts')
        ORDER BY array_position(['raw', 'staging', 'marts'], schema_name), table_name
    """).fetchall()
    return {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for (table,) in tables}


def databaseSize() -> str:
    return f"{DB_PATH.stat().st_size / 1e9:.2f} GB"


def terminalTable(counts: dict[str, int]) -> Table:
    """One section per layer, the layer name coloured once at the start of its section."""
    table = Table(title="IMDb warehouse", title_style="bold", caption=f"database size {databaseSize()}")
    table.add_column("layer")
    table.add_column("table")
    table.add_column("rows", justify="right")
    previous_layer = None
    for full_name, rows in counts.items():
        layer, table_name = full_name.split(".")
        if previous_layer and layer != previous_layer:
            table.add_section()
        layer_cell = f"[{LAYER_COLOURS[layer]}]{layer}[/]" if layer != previous_layer else ""
        table.add_row(layer_cell, table_name, f"{rows:,}")
        previous_layer = layer
    return table


def markdownReport(counts: dict[str, int]) -> str:
    lines = ["## IMDb warehouse", "", "| table | rows |", "|---|---:|"]
    lines += [f"| {table} | {rows:,} |" for table, rows in counts.items()]
    lines += ["", f"Database size: {databaseSize()}"]
    return "\n".join(lines)


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"No database found at {DB_PATH}. Run `make build` first.")
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        counts = rowCounts(connection)

    Console().print(terminalTable(counts))
    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):          # set only inside GitHub Actions
        with open(summary_path, "a") as summary:
            summary.write(markdownReport(counts) + "\n")


if __name__ == "__main__":
    main()