"""
Terminal output formatting: one console, progress bars, timed stages and a timing log.

Prints a ✓ line with its duration,
Appends a line to data/timings.log, and a command with several
Stages ends with a table of where the time went

`make timings` summarises the log across all runs.
"""
import atexit
import logging
import resource
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    ProgressColumn,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from rich.table import Table

from imdb_analytics.paths import DATA_DIR

TIMINGS_LOG = DATA_DIR / "timings.log"
COMMAND = Path(sys.argv[0]).stem                # imdb-build-db, layout, render_site, …
console = Console()
finished_stages: list[tuple[str, float]] = []


def formatDuration(seconds: float) -> str:
    """0.4 s · 45.2 s · 12 min 05 s · 1 h 05 min"""
    if seconds < 60:
        return f"{seconds:.1f} s"
    minutes, whole_seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes:02d} min" if hours else f"{minutes} min {whole_seconds:02d} s"


def formatSize(byte_count: int) -> str:
    return f"{byte_count / 1e9:,.2f} GB" if byte_count >= 1e9 else f"{byte_count / 1e6:,.1f} MB"


def peakMemoryGigabytes() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / 1e9 if sys.platform == "darwin" else peak / 1e6          # bytes on macOS, kilobytes on Linux


def progress(*columns: ProgressColumn) -> Progress:
    """A progress bar with elapsed time and ETA, plus any extra columns."""
    return Progress(SpinnerColumn(), TextColumn("[bold]{task.description}"), BarColumn(), TaskProgressColumn(),
                    *columns, TimeElapsedColumn(), TextColumn("eta"), TimeRemainingColumn(),
                    console=console, refresh_per_second=4, speed_estimate_period=3600)


def timingsLogger() -> logging.Logger:
    """One tab-separated line per stage: time, command, stage, status, seconds, peak memory in GB."""
    logger = logging.getLogger("imdb_analytics.timings")
    if not logger.handlers:
        DATA_DIR.mkdir(exist_ok=True)
        handler = logging.FileHandler(TIMINGS_LOG)
        handler.setFormatter(logging.Formatter("%(asctime)s\t%(message)s", "%Y-%m-%d %H:%M:%S"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


@contextmanager
def stage(name: str):
    """Time a step. Set `.detail` on the object it yields to show a result on the ✓ line."""
    result = SimpleNamespace(detail="")
    start_time = time.perf_counter()
    succeeded = False
    try:
        yield result
        succeeded = True
    finally:
        seconds = time.perf_counter() - start_time
        finished_stages.append((name, seconds))
        console.print(f"{'[green]✓' if succeeded else '[red]✗'}[/] {name} [dim]{formatDuration(seconds)}[/] {result.detail}")
        timingsLogger().info("\t".join([COMMAND, name, "ok" if succeeded else "failed",
                                        f"{seconds:.2f}", f"{peakMemoryGigabytes():.2f}"]))


@atexit.register
def showTimeSummary() -> None:
    """At the end of a command with several stages: where the time went, slowest first."""
    if len(finished_stages) < 2:
        return
    total_seconds = sum(seconds for _, seconds in finished_stages)
    table = Table(title="Time per stage", title_style="bold",
                  caption=f"total {formatDuration(total_seconds)} · peak memory {peakMemoryGigabytes():.1f} GB")
    for column, justify in (("stage", "left"), ("time", "right"), ("share", "right"), ("", "left")):
        table.add_column(column, justify=justify)
    for name, seconds in sorted(finished_stages, key=lambda finished: -finished[1]):
        share = seconds / total_seconds if total_seconds else 0
        table.add_row(name, formatDuration(seconds), f"{share:.0%}", f"[cyan]{'█' * round(share * 30)}[/]")
    console.print(table)