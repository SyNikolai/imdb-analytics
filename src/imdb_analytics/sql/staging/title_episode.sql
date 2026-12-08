SELECT imdb_id(tconst) AS tid, imdb_id(parentTconst) AS parentTid,
       TRY_CAST(seasonNumber AS INTEGER)  AS seasonNumber,
       TRY_CAST(episodeNumber AS INTEGER) AS episodeNumber
FROM raw.title_episode