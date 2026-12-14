"""Build the DuckDB warehouse from the downloads: raw → staging → marts, one .sql file per table in sql/<layer>/.

Skipped when the downloads, the SQL files and this file are unchanged since the last complete build.
"""
import hashlib
from pathlib import Path

import duckdb
from rich.console import Console

from imdb_analytics.paths import DATA_DIR, DB_FILES, DB_PATH

SQL_DIR = Path(__file__).with_name("sql")
MARTS_ORDER: tuple[str, ...] = ()            # v2 marts will be added here
RAW_QUERY = ("SELECT * FROM read_csv(?, delim = '\t', header = true, nullstr = '\\N', "
             "quote = '', escape = '', all_varchar = true)")
SETUP_QUERY = """
    CREATE SCHEMA meta; CREATE SCHEMA raw; CREATE SCHEMA staging; CREATE SCHEMA marts;
    CREATE TEMP MACRO imdb_id(s) AS TRY_CAST(SUBSTR(s, 3) AS INTEGER);
"""
console = Console()


def buildFingerprint(source_files: list[Path]) -> str:
    """A hash of everything the warehouse depends on: the downloads, the SQL files and this builder."""
    parts = [f"{path.name}:{path.stat().st_size}:{int(path.stat().st_mtime)}".encode() for path in source_files]
    parts += [path.read_bytes() for path in [*sorted(SQL_DIR.rglob("*.sql")), Path(__file__)]]
    return hashlib.sha256(b"\0".join(parts)).hexdigest()


def storedFingerprint() -> str | None:
    """The fingerprint saved by the last complete build, or None when there is none."""
    if not DB_PATH.exists():
        return None
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        try:
            return connection.execute("SELECT fingerprint FROM meta.build").fetchone()[0]
        except duckdb.CatalogException:
            return None


def createTable(connection: duckdb.DuckDBPyConnection, table: str, query: str, parameters=None) -> None:
    connection.execute(f"CREATE TABLE {table} AS {query}", parameters)
    row_count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    console.print(f"[green]✓[/] {table} [dim]{row_count:,} rows[/]")


def main() -> None:
    source_files = sorted(DATA_DIR.glob("*.tsv.gz"))
    if not source_files:
        raise SystemExit(f"No .tsv.gz files in {DATA_DIR}. Run `make download` first.")
    fingerprint = buildFingerprint(source_files)
    if storedFingerprint() == fingerprint:
        console.print(f"[bold green]Warehouse up to date:[/] {DB_PATH}")
        return

    for database_file in DB_FILES:
        database_file.unlink(missing_ok=True)                 # always from scratch: same input, same warehouse
    layers = {"staging": sorted(path.stem for path in (SQL_DIR / "staging").glob("*.sql")), "marts": MARTS_ORDER}
    with duckdb.connect(str(DB_PATH)) as connection:
        connection.execute(SETUP_QUERY)
        for path in source_files:
            raw_table = path.name.removesuffix(".tsv.gz").replace(".", "_")      # title.basics → title_basics
            createTable(connection, f"raw.{raw_table}", RAW_QUERY, [str(path)])
        for layer, tables in layers.items():
            for table in tables:
                createTable(connection, f"{layer}.{table}", (SQL_DIR / layer / f"{table}.sql").read_text())
        connection.execute("CREATE TABLE meta.build AS SELECT ? AS fingerprint, now() AS built_at", [fingerprint])
    console.print(f"[bold green]Warehouse built:[/] {DB_PATH}")


if __name__ == "__main__":
    main()