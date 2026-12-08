SELECT imdb_id(tconst) AS tid, TRY_CAST(ordering AS SMALLINT) AS ordering,
       imdb_id(nconst) AS nid, category, job, characters
FROM raw.title_principals