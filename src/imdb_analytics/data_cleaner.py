"""Delete the downloaded source files once the warehouse exists."""
from rich.table import Table

from imdb_analytics.paths import DATA_DIR, DB_PATH
from imdb_analytics.terminal import console, formatSize


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"No database found at {DB_PATH}; no file was deleted. Run `make build` first.")

    table = Table(title="Cleanup", title_style="bold")
    table.add_column("file")
    table.add_column("size", justify="right")
    freed_bytes = 0
    for path in sorted(DATA_DIR.glob("*.tsv*")):
        freed_bytes += path.stat().st_size
        table.add_row(f"[red]deleted[/] {path.name}", formatSize(path.stat().st_size))
        path.unlink()
    table.add_section()
    table.add_row("[bold]freed", f"[bold]{formatSize(freed_bytes)}")
    table.add_row(f"[green]kept[/] {DB_PATH.name}", formatSize(DB_PATH.stat().st_size))
    console.print(table)


if __name__ == "__main__":
    main()