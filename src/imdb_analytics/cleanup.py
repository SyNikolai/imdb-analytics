"""`make cleanup`: delete the downloaded IMDb files (and unfinished .part files) and the warehouse."""
from imdb_analytics.delete import console, removePaths
from imdb_analytics.paths import DATA_DIR, DB_FILES


def main() -> None:
    paths = sorted(DATA_DIR.glob("*.tsv*")) + [path for path in DB_FILES if path.exists()]
    if not paths:
        console.print("[dim]Nothing to clean up: no downloads and no database.[/]")
        return
    removePaths("Cleanup", paths)


if __name__ == "__main__":
    main()