"""Settings for the map scripts; the terminal helpers are re-exported so every stage imports from one place."""
import os
import tomllib
from pathlib import Path

from imdb_analytics.paths import ROOT
from imdb_analytics.terminal import console, progress, stage

CONFIG = tomllib.loads(Path(os.environ.get("MAP_CONFIG", ROOT / "map.toml")).read_text())

__all__ = ["CONFIG", "console", "progress", "stage"]