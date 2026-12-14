"""Download every .tsv.gz file listed on the IMDb datasets page into data/."""
import re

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
CHUNK_BYTES = 1024**2
console = Console()


def findLinks(session: requests.Session) -> list[str]:
    """Links to the .tsv.gz files on the datasets page, without duplicates."""
    page = session.get(DATASETS_URL, timeout=30)
    page.raise_for_status()
    return list(dict.fromkeys(re.findall(r'href="([^"]+\.tsv\.gz)"', page.text)))


def download(session: requests.Session, link: str, progress_bar: Progress) -> None:
    """Stream one file into data/ in 1 MB chunks, with its own progress bar."""
    destination = DATA_DIR / link.rsplit("/", 1)[-1]
    with session.get(link, stream=True, timeout=60) as response:
        response.raise_for_status()
        task = progress_bar.add_task(destination.name, total=int(response.headers.get("Content-Length", 0)) or None)
        with open(destination, "wb") as file:
            for chunk in response.iter_content(chunk_size=CHUNK_BYTES):
                file.write(chunk)
                progress_bar.advance(task, len(chunk))


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    columns = (TextColumn("[bold]{task.description}"), BarColumn(), DownloadColumn(), TransferSpeedColumn(),
               TimeRemainingColumn())
    with requests.Session() as session, Progress(*columns, console=console) as progress_bar:
        links = findLinks(session)
        if not links:
            raise SystemExit(f"No .tsv.gz links found on {DATASETS_URL}")
        for link in links:
            download(session, link, progress_bar)
    console.print(f"[bold green]Downloaded {len(links)} files[/] to {DATA_DIR}")


if __name__ == "__main__":
    main()