SELECT imdb_id(nconst) AS nid, primaryName,
       TRY_CAST(birthYear AS SMALLINT) AS birthYear,
       TRY_CAST(deathYear AS SMALLINT) AS deathYear
FROM raw.name_basics