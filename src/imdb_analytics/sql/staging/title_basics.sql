SELECT imdb_id(tconst) AS tid, titleType, primaryTitle, originalTitle,
       isAdult = '1'                       AS isAdult,
       TRY_CAST(startYear AS SMALLINT)     AS startYear,
       TRY_CAST(endYear AS SMALLINT)       AS endYear,
       TRY_CAST(runtimeMinutes AS INTEGER) AS runtimeMinutes,
       string_split(genres, ',')           AS genres
FROM raw.title_basics