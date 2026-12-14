# warehouse (version 2's pipeline targets are added here as they are built)
all: download build test

download:
	uv run imdb-download

build:
	uv run imdb-build-db

test:
	uv run pytest

timings:
	uv run imdb-timings

# cleaning up
cleanup:
	uv run imdb-cleanup

delete:
	uv run imdb-delete $(TARGET)

.PHONY: all download build test timings cleanup delete