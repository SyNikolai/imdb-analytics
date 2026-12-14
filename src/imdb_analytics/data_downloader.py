"""Download the IMDb .tsv.gz files into data/, skipping files that are unchanged on the server."""
import os
import re
from email.utils import parsedate_to_datetime

import requests
from rich.console import Console
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)

from imdb_analytics.paths import DATA_DIR

DATASETS_URL = "https://datasets.imdbws.com/"
console = Console()


def serverVersion(headers) -> tuple[int, int] | None:
    """(size, modification time) of the file on the server, or None when the headers do not say."""
    if "Content-Length" in headers and "Last-Modified" in headers:
        return int(headers["Content-Length"]), int(parsedate_to_datetime(headers["Last-Modified"]).timestamp())
    return None


def download(session: requests.Session, link: str, progress_bar: Progress) -> bool:
    """Stream one file through a .part file; return False when the local copy already matches the server."""
    destination = DATA_DIR / link.rsplit("/", 1)[-1]
    remote_version = serverVersion(session.head(link, timeout=30, allow_redirects=True).headers)
    if remote_version and destination.exists() and \
            remote_version == (destination.stat().st_size, int(destination.stat().st_mtime)):
        console.print(f"[dim]– {destination.name} unchanged[/]")
        return False

    partial_file = destination.with_name(f"{destination.name}.part")
    with session.get(link, stream=True, timeout=60) as response, open(partial_file, "wb") as file:
        response.raise_for_status()
        task = progress_bar.add_task(destination.name, total=int(response.headers.get("Content-Length", 0)) or None)
        for chunk in response.iter_content(chunk_size=1024**2):
            progress_bar.advance(task, file.write(chunk))
    partial_file.replace(destination)                                # only a complete file gets the real name
    if remote_version:
        os.utime(destination, (remote_version[1], remote_version[1]))   # next run compares with the server's time
    return True


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    columns = (TextColumn("[bold]{task.description}"), BarColumn(), DownloadColumn(), TransferSpeedColumn(),
               TimeRemainingColumn())
    with requests.Session() as session, Progress(*columns, console=console) as progress_bar:
        page = session.get(DATASETS_URL, timeout=30)
        page.raise_for_status()
        links = list(dict.fromkeys(re.findall(r'href="([^"]+\.tsv\.gz)"', page.text)))
        if not links:
            raise SystemExit(f"No .tsv.gz links found on {DATASETS_URL}")
        downloaded_count = sum(download(session, link, progress_bar) for link in links)
    console.print(f"[bold green]Downloaded {downloaded_count}, unchanged {len(links) - downloaded_count}[/] "
                  f"in {DATA_DIR}")


if __name__ == "__main__":
    main()