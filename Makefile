DB_PATH ?= data/imdb.duckdb

all:
	uv run imdb-download
	uv run imdb-build-db
	uv run imdb-verify-db
	uv run imdb-cleanup

download:
	uv run imdb-download

build:
	uv run imdb-build-db

verify:
	uv run imdb-verify-db

cleanup:
	uv run imdb-cleanup

delete:
	@[ -f "$(DB_PATH)" ] && rm -f "$(DB_PATH)" "$(DB_PATH).wal" && echo "Deleted $(DB_PATH)." || echo "No database at $(DB_PATH)."

graph-setup:
	uv sync --group graph

layout:
	uv run --group graph python scripts/layout.py

map:
	uv run --group graph python scripts/render_site.py

test-map:
	rm -f data/layout_checkpoint.npz
	MAP_CONFIG=map.test.toml uv run --group graph python scripts/layout.py
	MAP_CONFIG=map.test.toml uv run --group graph python scripts/render_site.py

preview:
	@echo "Open http://localhost:8000"
	uv run python -m http.server -d site 8000

publish:
	uv run --group graph ghp-import -n -p -f -o site

.PHONY: all download build verify cleanup delete graph-setup layout map test-map preview publish