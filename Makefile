DB_PATH := data/imdb.duckdb
GRAPH   := uv run --group graph python
TEST    := MAP_CONFIG=map.test.toml

# warehouse (same order as CI)
all: download build export test report cleanup

download:
	uv run imdb-download

build:
	uv run imdb-build-db

export:
	uv run imdb-export-parquet

test:
	uv run pytest

report:
	uv run imdb-report

cleanup:
	uv run imdb-cleanup

timings:
	uv run imdb-timings

# collaboration map and site
graph-setup:
	uv sync --group graph

layout:
	$(GRAPH) scripts/layout.py

map:
	$(GRAPH) scripts/render_site.py

test-map:
	$(TEST) $(GRAPH) scripts/layout.py
	$(TEST) $(GRAPH) scripts/render_site.py

article:
	$(GRAPH) scripts/build_article.py

preview:
	@echo "Open http://localhost:8000"
	uv run python -m http.server -d site 8000

publish: article
	find site -name .DS_Store -delete
	uv run --group graph ghp-import -n -p -f -o site

# cleaning up
delete:
	@[ -f "$(DB_PATH)" ] && rm -f "$(DB_PATH)" "$(DB_PATH).wal" && echo "Deleted $(DB_PATH)." || echo "No database at $(DB_PATH)."

purge:
	@read -p "Delete all IMDb data, databases and generated site files? [y/N] " answer && [ "$$answer" = y ]
	rm -rf data/* site/tiles_files site/tiles.dzi site/people.json site/map_info.json site/collaborations site/index.html site/findings.json
	@echo "Purged. Run 'make all' to start again."

.PHONY: all download build export test report cleanup timings graph-setup layout map test-map article preview publish delete purge