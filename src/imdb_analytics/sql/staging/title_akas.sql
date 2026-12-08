SELECT imdb_id(titleId) AS tid, TRY_CAST(ordering AS SMALLINT) AS ordering,
       title, region, language, types, attributes,
       isOriginalTitle = '1' AS isOriginalTitle
FROM raw.title_akas