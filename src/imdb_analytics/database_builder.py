import os
import duckdb
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(ROOT, "data")
DB_PATH = os.path.join(DATA_DIR, "imdb.duckdb")

def tableName(filename: str) -> str:
    """ title.basics.tsv.gz (filename) -> title_basics (name of table in db) """
    return filename.removesuffix(".gz").removesuffix(".tsv").replace(".", "_")

def loadRaw(con: duckdb.DuckDPyConnection, table: str, path: str) -> None:
    """ Raw level -> load each file as is """
    con.execute(f"""
        CREATE OR REPLACE TABLE raw.{table} AS
        SELECT * FROM read_csv(?, delim = '\t',  header = true, nullstr = '\\N', quote = '', escape = '', all_varchar = true) """, [path])

    rows = con.execute(f"SELECT COUNT(*) FROM raw.{table}").fetchone()[0]
    print(f" raw.{table}: {rows:,} rows")

def buildStaging(con: duckdb.DuckDBPyConnection) -> None:
    """ Staging level -> type casting proeprly, stripping the prefixes nm/tt from integers """

    # creating the macro imdb_id to be used in staging the tables
    con.execute("""
        CREATE OR REPLACE TEMP MACRO imdb_id(s) AS TRY_CAST(SUBSTR(s, 3) AS INTEGER)
    """)

    # title_principals
    con.execute("""
    CREATE OR REPLACE TABLE staging.title_principals AS
    SELECT CAST(SUBSTR(tconst, 3) AS INTEGER) AS tid,
           CAST(ordering AS INTEGER)          AS ordering,
           CAST(SUBSTR(nconst, 3) AS INTEGER) AS nid,
           category, job, characters
    FROM raw.title_principals """)

    # name_basics
    con.execute("""
    CREATE OR REPLACE TABLE staging.name_basics AS
    SELECT CAST(SUBSTR(nconst, 3) AS INTEGER) AS nid,
           primaryName,
           TRY_CAST(birthYear AS SMALLINT) AS birthYear,
           TRY_CAST(deathYear AS SMALLINT) AS deathYear
    FROM raw.name_basics""")

    # title_akas
    con.execute("""
    CREATE OR REPLACE TABLE staging.title_akas AS
    SELECT imdb_id(titleId)                 AS tid,
           TRY_CAST(ordering AS SMALLINT)   AS ordering,
           title,
           region,
           language,
           types,
           attributes,
           isOriginalTitle = '1'            AS isOriginalTitle
    FROM raw.title_akas""")

    # title_crew
    con.execute("""
    CREATE OR REPLACE TABLE staging.title_crew AS
    SELECT imdb_id(tconst)                                    AS tid,
           [imdb_id(n) FOR n IN string_split(directors, ',')] AS directors,
           [imdb_id(n) FOR n IN string_split(writers, ',')]   AS writers
    FROM raw.title_crew """)

    # title_episode
    con.execute("""
    CREATE OR REPLACE TABLE staging.title_episode AS
    SELECT imdb_id(tconst)                      AS tid,
           imdb_id(parentTconst)                AS parentTid,
           TRY_CAST(seasonNumber AS INTEGER)    AS seasonNumber,
           TRY_CAST(episodeNumber AS INTEGER)   AS episodeNumber
    FROM raw.title_episode""")

    # title_principals
    con.execute("""
    CREATE OR REPLACE TABLE staging.title_principals AS
    SELECT imdb_id(tconst)                  AS tid,
           TRY_CAST(ordering AS SMALLINT)   AS ordering,
           imdb_id(nconst)                  AS nid,
           category,
           job,
           characters
    FROM raw.title_principals""")

    # title_ratings
    con.execute("""
    CREATE OR REPLACE TABLE staging.title_ratings AS
    SELECT imdb_id(tconst)                         AS tid,
           TRY_CAST(averageRating AS DECIMAL(3,1)) AS averageRating,
           TRY_CAST(numVotes AS INTEGER)           AS numVotes
    FROM raw.title_ratings """)


def buildMarts(con: duckdb.DuckDBPyConnection) -> None:
    """ Creating tables that will help in analysis according to everything I figured out from the notebook analysis """

    con.execute("SET enable_progress_bar = true")
    con.execute("SET enable_progress_bar_print = true")
    con.execute("SET progress_bar_time = 1000")


    start_all = time.perf_counter()


    con.execute("""
    CREATE OR REPLACE TABLE marts.person_title AS
    SELECT DISTINCT nid, tid FROM staging.title_principals
    """)

    con.execute("""
    CREATE OR REPLACE TABLE marts.edges AS
    SELECT a.nid AS u,
           b.nid AS v,
           COUNT(*) AS weight
    FROM marts.person_title a
    JOIN marts.person_title b ON a.tid = b.tid AND a.nid < b.nid
    GROUP BY ALL
    """)

    print(f"\nMarts done in {time.perf_counter() - start_all:,.1f} s")


def main() -> None:
    files = sorted(f for f in os.listdir(DATA_DIR) if f.endswith((".tsv", ".tsv.gz")))
    if not files:
        raise SystemExit(f"No .tsv files in {DATA_DIR}")
    
    conn = duckdb.connect(DB_PATH)
    try:

        for schema in ("raw", "staging", "marts"):
            conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")

        for filename in files:
            loadRaw(conn, tableName(filename), os.path.join(DATA_DIR, filename))
        
        buildStaging(conn)
        buildMarts(conn)
            
        conn.commit()

    finally:
        conn.close() # Used finally because we need to always close the connection, and with finally it is guaranted to be executed 
    
    print(f"Done: {len(files)} tables in {DB_PATH}")

if __name__ == "__main__":
    main()