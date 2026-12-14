"""Project path management"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "imdb.duckdb"
DB_FILES = (DB_PATH, DATA_DIR / "imdb.duckdb.wal")       # the database and its write-ahead log
SITE_DIR = ROOT / "site"