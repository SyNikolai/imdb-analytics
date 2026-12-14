# warehouse (version 2's pipeline targets are added here as they are built)
all: download build test

download:
	uv run imdb-download

build:
	uv run imdb-build-db

test:
	uv run pytest

rebuild: # in case i want to build again the database from the data
	uv run imdb-delete data/imdb.duckdb
	uv run imdb-build-db

# cleaning up
cleanup:
	uv run imdb-cleanup

ifeq (delete,$(firstword $(MAKECMDGOALS)))
  DELETE_TARGETS := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  .PHONY: $(DELETE_TARGETS)
  $(eval $(DELETE_TARGETS):;@:)
endif

delete:
	uv run imdb-delete $(DELETE_TARGETS)

.PHONY: all download build test rebuild cleanup delete