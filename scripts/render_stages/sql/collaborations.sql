-- One row per bucket file, already as JSON: each person's nid mapped to a list of
-- [name, nid, px, py, together, [[title, year], ...]] entries, strongest collaborator first.
-- Ranks pairs by counts first (cheap, can spill to disk), then builds title lists only for the pairs kept.
-- Python fills in the collaborator name and pixel position expressions; $-names are query parameters.
WITH pair_titles AS (               -- one row per title a site person shared with someone
    SELECT person.nid, collaborator.nid AS collaborator_nid, person.tid
    FROM site_people
    JOIN marts.individual_project person USING (nid)
    JOIN marts.individual_project collaborator ON collaborator.tid = person.tid AND collaborator.nid <> person.nid
),
strongest AS (                      -- each person's strongest collaborators, by number of shared titles
    SELECT nid, collaborator_nid, COUNT(*) AS shared_count,
           ROW_NUMBER() OVER (PARTITION BY nid ORDER BY COUNT(*) DESC, collaborator_nid) AS collaborator_rank
    FROM pair_titles
    GROUP BY nid, collaborator_nid
    QUALIFY collaborator_rank <= $collaborators
),
kept_titles AS (                    -- the first few shared titles, only for the pairs kept
    SELECT strongest.nid, strongest.collaborator_nid,
           title.primaryTitle AS title, CAST(title.startYear AS VARCHAR) AS year,
           ROW_NUMBER() OVER (PARTITION BY strongest.nid, strongest.collaborator_nid
                              ORDER BY title.startYear, pair_titles.tid) AS title_rank
    FROM strongest
    JOIN pair_titles USING (nid, collaborator_nid)
    LEFT JOIN staging.title_basics title ON title.tid = pair_titles.tid
    QUALIFY title_rank <= $titles
),
titles_per_pair AS (
    SELECT nid, collaborator_nid, list([title, year] ORDER BY title_rank) AS shared_titles
    FROM kept_titles
    GROUP BY nid, collaborator_nid
),
collaborator_entries AS (
    SELECT strongest.nid, strongest.collaborator_rank,
           json_array({collaborator_name}, strongest.collaborator_nid, {pixel_x}, {pixel_y},
                      strongest.shared_count, titles_per_pair.shared_titles) AS entry
    FROM strongest
    JOIN titles_per_pair USING (nid, collaborator_nid)
    JOIN marts.vertices collaborator_vertex
      ON collaborator_vertex.kind = 'individual' AND collaborator_vertex.imdb_id = strongest.collaborator_nid
    JOIN marts.layout layout_position ON layout_position.vid = collaborator_vertex.vid
    LEFT JOIN staging.name_basics collaborator_name ON collaborator_name.nid = strongest.collaborator_nid
),
per_person AS (
    SELECT nid, to_json(list(entry ORDER BY collaborator_rank)) AS collaborators
    FROM collaborator_entries
    GROUP BY nid
)
SELECT nid % $buckets AS bucket_number, json_group_object(nid::VARCHAR, collaborators) AS people_in_bucket
FROM per_person
GROUP BY bucket_number