"""Build the DuckDB warehouse from the downloaded IMDb files: raw -> staging -> marts.

Every staging and marts table is one .sql file in imdb_analytics/sql/<layer>/, named after the table.
"""
from pathlib import Path

import duckdb
from rich.console import Console

from imdb_analytics.paths import DATA_DIR, DB_PATH

SCHEMAS = ("raw", "staging", "marts")
SQL_DIR = Path(__file__).with_name("sql")
TITLE_TYPES = ", ".join(f"'{title_type}'" for title_type in ("movie", "tvMovie", "tvSeries", "tvMiniSeries"))
MARTS_ORDER: tuple[str, ...] = ()            # v2 marts will be added here
console = Console()

RAW_QUERY = """
    SELECT * FROM read_csv(?, delim = '\t', header = true, nullstr = '\\N',
                           quote = '', escape = '', all_varchar = true)
"""


def layerQuery(layer: str, table: str) -> str:
    return (SQL_DIR / layer / f"{table}.sql").read_text().format(title_types=TITLE_TYPES)


STAGING_QUERIES = {path.stem: layerQuery("staging", path.stem) for path in sorted((SQL_DIR / "staging").glob("*.sql"))}
MARTS_QUERIES = {table: layerQuery("marts", table) for table in MARTS_ORDER}


def tableName(path: Path) -> str:
    """title.basics.tsv.gz → title_basics"""
    return path.name.removesuffix(".gz").removesuffix(".tsv").replace(".", "_")


def createTable(connection: duckdb.DuckDBPyConnection, table: str, query: str, parameters=None) -> None:
    connection.execute(f"CREATE OR REPLACE TABLE {table} AS {query}", parameters)
    row_count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    console.print(f"[green]✓[/] {table} [dim]{row_count:,} rows[/]")


def main() -> None:
    source_files = sorted(DATA_DIR.glob("*.tsv*"))
    if not source_files:
        raise SystemExit(f"No .tsv files in {DATA_DIR}. Run `make download` first.")

    with duckdb.connect(str(DB_PATH)) as connection:
        for schema in SCHEMAS:
            connection.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        connection.execute("CREATE OR REPLACE TEMP MACRO imdb_id(s) AS TRY_CAST(SUBSTR(s, 3) AS INTEGER)")
        for path in source_files:
            createTable(connection, f"raw.{tableName(path)}", RAW_QUERY, [str(path)])
        for layer, queries in (("staging", STAGING_QUERIES), ("marts", MARTS_QUERIES)):
            for table, query in queries.items():
                createTable(connection, f"{layer}.{table}", query)
    console.print(f"[bold green]Warehouse built:[/] {DB_PATH}")


if __name__ == "__main__":
    main()