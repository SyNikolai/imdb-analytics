import os
import resource
import sys
import time
import tomllib
from contextlib import contextmanager
from pathlib import Path

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    ProgressColumn,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from rich.text import Text

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "imdb.duckdb"
SITE_DIR = ROOT / "site"

CONFIG_PATH = Path(os.environ.get("MAP_CONFIG", ROOT / "map.toml"))
CONFIG = tomllib.loads(CONFIG_PATH.read_text())

console = Console()


class PeakMemory(ProgressColumn):
    """Peak memory of this process."""

    def render(self, task) -> Text:
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        peak_gigabytes = (
            peak / 1e9 if sys.platform == "darwin" else peak / 1e6
        )  # bytes on macOS, KB on Linux
        return Text(f"peak {peak_gigabytes:.1f} GB", style="magenta")


def progress() -> Progress:
    return Progress(
        SpinnerColumn(),
        TextColumn("[bold]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        TextColumn("eta"),
        TimeRemainingColumn(),
        PeakMemory(),
        console=console,
        refresh_per_second=4,
        speed_estimate_period=3600,
    )


@contextmanager
def stage(name: str):
    """Print a ✓ line with the elapsed time when the stage finishes."""
    start_time = time.perf_counter()
    yield
    console.print(
        f"[green]✓[/] {name} [dim]({formatDuration(time.perf_counter() - start_time)})[/]"
    )


def formatDuration(seconds: float) -> str:
    """45 s / 12 min / 1 h 05 min"""
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds} s"
    if seconds < 3600:
        return f"{seconds // 60} min"
    return f"{seconds // 3600} h {seconds % 3600 // 60:02d} min"
