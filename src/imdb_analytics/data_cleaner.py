"""Delete the downloaded source files once the warehouse exists."""
from imdb_analytics.paths import DATA_DIR, DB_PATH


def formatSize(byte_count: int) -> str:
    return f"{byte_count / 1e9:,.2f} GB" if byte_count >= 1e9 else f"{byte_count / 1e6:,.1f} MB"


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"No database found at {DB_PATH}; no file was deleted. Run `make build` first.")

    freed_bytes = 0
    for path in sorted(DATA_DIR.glob("*.tsv*")):
        size = path.stat().st_size
        path.unlink()
        freed_bytes += size
        print(f"Deleted {path.name:<24} {formatSize(size):>10}")

    print(f"\nFreed {'':<24} {formatSize(freed_bytes):>10}")
    print(f"Kept {DB_PATH.name:<24} {formatSize(DB_PATH.stat().st_size):>10}")


if __name__ == "__main__":
    main()