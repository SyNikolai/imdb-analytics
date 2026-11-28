DB_PATH ?= data/imdb.db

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
	uv run uv run imdb-verify-db

cleanup:
	uv run imdb-cleanup

delete:
	rm -f "$(DB_PATH)" "$(DB_PATH)-wal" "$(DB_PATH)-shm" "$(DB_PATH)-journal"
	@echo "SQL database deleted."

.PHONY: all delete download build verify cleanup delete