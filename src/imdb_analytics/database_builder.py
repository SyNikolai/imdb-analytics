"""Build the DuckDB warehouse from the downloaded IMDb files: raw -> staging -> marts."""
from pathlib import Path

import duckdb

from imdb_analytics.paths import DATA_DIR, DB_PATH

SCHEMAS = ("raw", "staging", "marts")
TITLE_TYPES = ", ".join(f"'{title_type}'" for title_type in ("movie", "tvMovie", "tvSeries", "tvMiniSeries"))

RAW_QUERY = """
    SELECT * FROM read_csv(?, delim = '\t', header = true, nullstr = '\\N',
                           quote = '', escape = '', all_varchar = true)
"""

# staging: proper types, nm/tt prefixes stripped to integers (imdb_id macro), lists instead of comma strings
STAGING_QUERIES = {
    "title_basics": """
        SELECT imdb_id(tconst) AS tid, titleType, primaryTitle, originalTitle,
               isAdult = '1'                       AS isAdult,
               TRY_CAST(startYear AS SMALLINT)     AS startYear,
               TRY_CAST(endYear AS SMALLINT)       AS endYear,
               TRY_CAST(runtimeMinutes AS INTEGER) AS runtimeMinutes,
               string_split(genres, ',')           AS genres
        FROM raw.title_basics""",
    "title_principals": """
        SELECT imdb_id(tconst) AS tid, TRY_CAST(ordering AS SMALLINT) AS ordering,
               imdb_id(nconst) AS nid, category, job, characters
        FROM raw.title_principals""",
    "name_basics": """
        SELECT imdb_id(nconst) AS nid, primaryName,
               TRY_CAST(birthYear AS SMALLINT) AS birthYear,
               TRY_CAST(deathYear AS SMALLINT) AS deathYear
        FROM raw.name_basics""",
    "title_akas": """
        SELECT imdb_id(titleId) AS tid, TRY_CAST(ordering AS SMALLINT) AS ordering,
               title, region, language, types, attributes,
               isOriginalTitle = '1' AS isOriginalTitle
        FROM raw.title_akas""",
    "title_crew": """
        SELECT imdb_id(tconst) AS tid,
               [imdb_id(n) FOR n IN string_split(directors, ',')] AS directors,
               [imdb_id(n) FOR n IN string_split(writers, ',')]   AS writers
        FROM raw.title_crew""",
    "title_episode": """
        SELECT imdb_id(tconst) AS tid, imdb_id(parentTconst) AS parentTid,
               TRY_CAST(seasonNumber AS INTEGER)  AS seasonNumber,
               TRY_CAST(episodeNumber AS INTEGER) AS episodeNumber
        FROM raw.title_episode""",
    "title_ratings": """
        SELECT imdb_id(tconst) AS tid,
               TRY_CAST(averageRating AS DECIMAL(3, 1)) AS averageRating,
               TRY_CAST(numVotes AS INTEGER)            AS numVotes
        FROM raw.title_ratings""",
}

# marts: the bipartite individual–project graph 
MARTS_QUERIES = {
    "individual_project": f"""
        SELECT DISTINCT principal.nid, principal.tid
        FROM staging.title_principals principal
        JOIN staging.title_basics title USING (tid)
        WHERE title.titleType IN ({TITLE_TYPES})""",
    "vertices": """
        WITH individuals AS (SELECT DISTINCT nid FROM marts.individual_project),
             projects    AS (SELECT DISTINCT tid FROM marts.individual_project)
        SELECT (ROW_NUMBER() OVER (ORDER BY nid) - 1)::INTEGER AS vid, 'individual' AS kind, nid AS imdb_id
        FROM individuals
        UNION ALL
        SELECT ((SELECT COUNT(*) FROM individuals) + ROW_NUMBER() OVER (ORDER BY tid) - 1)::INTEGER,
               'project', tid
        FROM projects""",
}


def tableName(path: Path) -> str:
    """title.basics.tsv.gz → title_basics"""
    return path.name.removesuffix(".gz").removesuffix(".tsv").replace(".", "_")


def createTable(connection: duckdb.DuckDBPyConnection, table: str, query: str, parameters=None) -> None:
    connection.execute(f"CREATE OR REPLACE TABLE {table} AS {query}", parameters)
    rows = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f" {table}: {rows:,} rows", flush=True)


def main() -> None:
    source_files = sorted(DATA_DIR.glob("*.tsv*"))
    if not source_files:
        raise SystemExit(f"No .tsv files in {DATA_DIR}. Run `make download` first.")

    with duckdb.connect(str(DB_PATH)) as connection:
        for schema in SCHEMAS:
            connection.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        for path in source_files:
            createTable(connection, f"raw.{tableName(path)}", RAW_QUERY, [str(path)])

        connection.execute("CREATE OR REPLACE TEMP MACRO imdb_id(s) AS TRY_CAST(SUBSTR(s, 3) AS INTEGER)")
        for table, query in STAGING_QUERIES.items():
            createTable(connection, f"staging.{table}", query)
        for table, query in MARTS_QUERIES.items():
            createTable(connection, f"marts.{table}", query)

    print(f"Done: {DB_PATH}")


if __name__ == "__main__":
    main()