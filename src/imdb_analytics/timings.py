"""`make timings`: the slowest stages across every logged run, from data/timings.log."""
import statistics
from collections import defaultdict

from rich.table import Table

from imdb_analytics.terminal import TIMINGS_LOG, console, formatDuration

SHOWN_STAGES = 20


def main() -> None:
    if not TIMINGS_LOG.exists():
        raise SystemExit(f"No timings yet: {TIMINGS_LOG.name} is written by the first command that runs.")
    durations: dict[tuple[str, str], list[float]] = defaultdict(list)
    peak_memory: dict[tuple[str, str], float] = defaultdict(float)
    for line in TIMINGS_LOG.read_text().splitlines():
        _, command, stage_name, status, seconds, peak_gigabytes = line.split("\t")
        if status == "ok":
            durations[command, stage_name].append(float(seconds))
            peak_memory[command, stage_name] = max(peak_memory[command, stage_name], float(peak_gigabytes))

    table = Table(title="Slowest stages across all runs", title_style="bold", caption=str(TIMINGS_LOG))
    for column, justify in (("command", "left"), ("stage", "left"), ("runs", "right"),
                            ("median", "right"), ("last", "right"), ("peak memory", "right")):
        table.add_column(column, justify=justify)
    ranked = sorted(durations.items(), key=lambda item: -statistics.median(item[1]))
    for key, runs in ranked[:SHOWN_STAGES]:
        table.add_row(*key, str(len(runs)), formatDuration(statistics.median(runs)), formatDuration(runs[-1]),
                      f"{peak_memory[key]:.1f} GB")
    console.print(table)


if __name__ == "__main__":
    main()