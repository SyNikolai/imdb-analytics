-- the bipartite graph's edges: who worked on which film, TV film, series or mini-series
SELECT DISTINCT principal.nid, principal.tid
FROM staging.title_principals principal
JOIN staging.title_basics title USING (tid)
WHERE title.titleType IN ({title_types})