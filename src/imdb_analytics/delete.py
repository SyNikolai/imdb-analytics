"""`make delete <target>`: delete data/, site/, or one folder or file inside them, after asking."""
import shutil
import sys
from pathlib import Path

from rich.console import Console
from rich.prompt import Confirm
from rich.table import Column, Table

from imdb_analytics.paths import DATA_DIR, ROOT, SITE_DIR

DELETABLE_DIRS = (DATA_DIR, SITE_DIR)          # nothing outside these folders can be deleted
console = Console()


def formatSize(byte_count: int) -> str:
    return f"{byte_count / 1e9:,.2f} GB" if byte_count >= 1e9 else f"{byte_count / 1e6:,.1f} MB"


def pathSize(path: Path) -> int:
    files = [path] if path.is_file() else [file for file in path.rglob("*") if file.is_file()]
    return sum(file.stat().st_size for file in files)


def removePaths(title: str, paths: list[Path]) -> None:
    """Delete files and folders, and show what was deleted and how much space was freed."""
    table = Table("path", Column("size", justify="right"), title=title, title_style="bold")
    sizes = [pathSize(path) for path in paths]
    for path, size in zip(paths, sizes, strict=True):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        table.add_row(f"[red]deleted[/] {path.relative_to(ROOT)}", formatSize(size))
    table.add_section()
    table.add_row("[bold]freed", f"[bold]{formatSize(sum(sizes))}")
    console.print(table)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: make delete <target>   (data, site, or a folder or file inside them)")
    target = (ROOT / sys.argv[1]).resolve()
    if not any(target.is_relative_to(directory) for directory in DELETABLE_DIRS):
        raise SystemExit(f"Refusing to delete {sys.argv[1]}: only data/, site/ or what is inside them can be deleted.")
    if not target.exists():
        console.print(f"[dim]Nothing to delete: {sys.argv[1]} does not exist.[/]")
        return
    if Confirm.ask(f"Delete [bold]{target.relative_to(ROOT)}[/] ({formatSize(pathSize(target))})?", default=False):
        removePaths("Delete", [target])


if __name__ == "__main__":
    main()