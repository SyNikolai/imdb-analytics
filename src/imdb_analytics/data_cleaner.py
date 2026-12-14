"""Remove generated files: `cleanup` deletes the downloads and the warehouse, `delete` removes one chosen target."""
import shutil
import sys
from pathlib import Path

from rich.console import Console
from rich.prompt import Confirm
from rich.table import Table

from imdb_analytics.paths import DATA_DIR, DB_PATH, ROOT, SITE_DIR

DELETABLE_DIRS = (DATA_DIR, SITE_DIR)    # nothing outside these folders can be deleted
console = Console()


def formatSize(byte_count: int) -> str:
    return f"{byte_count / 1e9:,.2f} GB" if byte_count >= 1e9 else f"{byte_count / 1e6:,.1f} MB"


def pathSize(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(child.stat().st_size for child in path.rglob("*") if child.is_file())


def removePaths(title: str, paths: list[Path]) -> None:
    table = Table(title=title, title_style="bold")
    table.add_column("path")
    table.add_column("size", justify="right")
    freed_bytes = 0
    for path in paths:
        size = pathSize(path)
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        freed_bytes += size
        table.add_row(f"[red]deleted[/] {path.relative_to(ROOT)}", formatSize(size))
    table.add_section()
    table.add_row("[bold]freed", f"[bold]{formatSize(freed_bytes)}")
    console.print(table)


def cleanup() -> None:
    """Delete the downloaded IMDb files and the warehouse built from them."""
    database_files = (DB_PATH, DB_PATH.with_name(f"{DB_PATH.name}.wal"))
    paths = sorted(DATA_DIR.glob("*.tsv*")) + [path for path in database_files if path.exists()]
    if not paths:
        raise SystemExit("Nothing to clean up: no downloads and no database.")
    removePaths("Cleanup", paths)


def delete() -> None:
    """Delete one folder or file inside data/ or site/, for example `make delete data/imdb.duckdb`."""
    if len(sys.argv) != 2:
        raise SystemExit("Usage: make delete <target>   (data, site, or a folder or file inside them)")
    target = (ROOT / sys.argv[1]).resolve()
    if not any(target.is_relative_to(directory) for directory in DELETABLE_DIRS):
        raise SystemExit(f"Refusing to delete {sys.argv[1]}: only data/, site/ or what is inside them can be deleted.")
    if not target.exists():
        raise SystemExit(f"Nothing to delete: {sys.argv[1]} does not exist.")
    if not Confirm.ask(f"Delete [bold]{target.relative_to(ROOT)}[/] ({formatSize(pathSize(target))})?", default=False):
        raise SystemExit("Nothing deleted.")
    removePaths("Delete", [target])