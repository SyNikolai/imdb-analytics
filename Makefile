DB_PATH := data/imdb.duckdb
GRAPH   := uv run --group graph python
TEST    := MAP_CONFIG=map.test.toml

# warehouse
all: download build export report test cleanup

download:
	uv run imdb-download

build:
	uv run imdb-build-db

report:
	uv run imdb-report

export:
	uv run imdb-export-parquet

test:
	uv run pytest

cleanup:
	uv run imdb-cleanup

# collaboration map
graph-setup:
	uv sync --group graph

layout:
	$(GRAPH) scripts/layout.py

map:
	$(GRAPH) scripts/render_site.py

test-map:
	$(TEST) $(GRAPH) scripts/layout.py
	$(TEST) $(GRAPH) scripts/render_site.py

preview:
	@echo "Open http://localhost:8000"
	uv run python -m http.server -d site 8000

article:
	uv run --group graph python scripts/build_article.py

publish: article
	uv run --group graph ghp-import -n -p -f -o site

# cleaning up
delete:
	@[ -f "$(DB_PATH)" ] && rm -f "$(DB_PATH)" "$(DB_PATH).wal" && echo "Deleted $(DB_PATH)." || echo "No database at $(DB_PATH)."

purge:
	@read -p "Delete all IMDb data, databases and generated site files? [y/N] " answer && [ "$$answer" = y ]
	rm -rf data/* site/tiles_files site/tiles.dzi site/people.json site/map_info.json site/collaborations site/index.html site/findings.json
	@echo "Purged. Run 'make all' to start again."

.PHONY: all download build report export test cleanup graph-setup layout map test-map preview article publish delete purge