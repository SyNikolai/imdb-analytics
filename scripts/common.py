import os
import resource
import sys
import tomllib
from pathlib import Path

from rich.console import Console
from rich.progress import ( BarColumn, MofNCompleteColumn,Progress,
                            ProgressColumn,SpinnerColumn, TaskProgressColumn,
                            TextColumn, TimeElapsedColumn, TimeRemainingColumn )

from rich.text import Text 

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "imdb.duckdb"
SITE_DIR = ROOT / "site"

CONFIG_PATH = Path(os.environ.get("MAP_CONFIG", ROOT/ "map.toml"))
CONFIG = tomllib.loads(CONFIG_PATH.read_text())

console = Console()


class PeakMemory(ProgressColumn):
    """ Peak memory of this proces """
    def render(self, task) -> Text:
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        peak_gigabytes = peak / 1e9 if sys.platform == "darwin" else peak / 1e6   # show bytes on macos, kb on linux
        return Text(f"peak {peak_gigabytes:.1f} GB", style="magenta")
    
def progress() -> Progress:
    return Progress(SpinnerColumn(), TextColumn("[bold]{task.description}"), BarColumn(),
        TaskProgressColumn(), MofNCompleteColumn(), TimeElapsedColumn(),
        TextColumn("eta"), TimeRemainingColumn(), PeakMemory(),
        console=console, refresh_per_second=4,
)
