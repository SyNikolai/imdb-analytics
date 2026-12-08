-- one id per vertex: individuals first (0 … P-1), then projects
WITH individuals AS (SELECT DISTINCT nid FROM marts.individual_project),
     projects    AS (SELECT DISTINCT tid FROM marts.individual_project)
SELECT (ROW_NUMBER() OVER (ORDER BY nid) - 1)::INTEGER AS vid, 'individual' AS kind, nid AS imdb_id
FROM individuals
UNION ALL
SELECT ((SELECT COUNT(*) FROM individuals) + ROW_NUMBER() OVER (ORDER BY tid) - 1)::INTEGER, 'project', tid
FROM projects