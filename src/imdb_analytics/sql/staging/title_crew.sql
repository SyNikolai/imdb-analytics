SELECT imdb_id(tconst) AS tid,
       [imdb_id(n) FOR n IN string_split(directors, ',')] AS directors,
       [imdb_id(n) FOR n IN string_split(writers, ',')]   AS writers
FROM raw.title_crew