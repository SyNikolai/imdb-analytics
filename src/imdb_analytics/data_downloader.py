"""Download every .tsv.gz file listed on the IMDb datasets page into data/."""
import requests

from imdb_analytics.paths import DATA_DIR

DATASETS_URL = "https://datasets.imdbws.com/"
CHUNK_BYTES = 1024**2


def findLinks(session: requests.Session) -> list[str]:
    """Links to the .tsv.gz files on the datasets page."""
    page = session.get(DATASETS_URL, timeout=30)
    page.raise_for_status()
    links = [piece.split('"')[0] for piece in page.text.split('href="')[1:]]
    return list(dict.fromkeys(link for link in links if link.endswith(".tsv.gz")))


def showProgress(downloaded_bytes: int, total_bytes: int) -> None:
    if total_bytes:
        print(f"\r {downloaded_bytes / 1e6:,.0f} / {total_bytes / 1e6:,.0f} MB "
              f"({downloaded_bytes / total_bytes:.0%})", end="", flush=True)
    else:
        print(f"\r {downloaded_bytes / 1e6:,.0f} MB", end="", flush=True)


def download(session: requests.Session, link: str) -> None:
    """Stream one file into data/, 1 MB chunks."""
    destination = DATA_DIR / link.rsplit("/", 1)[-1]
    print(f"Downloading {destination.name}")
    with session.get(link, stream=True, timeout=60) as response:
        response.raise_for_status()
        total_bytes = int(response.headers.get("Content-Length", 0))
        downloaded_bytes = 0
        with open(destination, "wb") as file:
            for chunk in response.iter_content(chunk_size=CHUNK_BYTES):
                file.write(chunk)
                downloaded_bytes += len(chunk)
                showProgress(downloaded_bytes, total_bytes)
    print()


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with requests.Session() as session:
        links = findLinks(session)
        if not links:
            raise SystemExit(f"No .tsv.gz links found on {DATASETS_URL}")
        for link in links:
            download(session, link)
    print(f"Done: {len(links)} files in {DATA_DIR}")


if __name__ == "__main__":
    main()