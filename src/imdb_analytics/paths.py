""" Project path management """
from pathlib import Path

ROOT =  Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "imdb.duckdb"
SITE_DIR = ROOT / "site"
PARQUET_DIR = DATA_DIR / "parquet"