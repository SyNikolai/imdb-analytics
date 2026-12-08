SELECT imdb_id(tconst) AS tid,
       TRY_CAST(averageRating AS DECIMAL(3, 1)) AS averageRating,
       TRY_CAST(numVotes AS INTEGER)            AS numVotes
FROM raw.title_ratings