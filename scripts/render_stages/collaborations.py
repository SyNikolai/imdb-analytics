"""Stage 4: each site person's strongest collaborators, in bucket files the viewer loads on demand."""
import json
import shutil

import pandas as pd

from common import CONFIG, console, stage
from imdb_analytics.paths import DATA_DIR, SITE_DIR
from render_stages.frame import PIXEL_X, PIXEL_Y, MapFrame
from render_stages.people import nameOrId

SETTINGS = CONFIG["render"]
COLLABORATORS_PER_PERSON = SETTINGS["collaborators_per_person"]
TITLES_PER_COLLABORATION = SETTINGS["titles_per_collaboration"]
COLLABORATION_BUCKETS = SETTINGS["collaboration_buckets"]
SPILL_DIRECTORY = DATA_DIR / "duckdb_temp"

# One row per bucket file, already as JSON: {"<nid>": [[name, nid, px, py, together, [[title, year], ...]], ...]}
# Ranks pairs by counts first (cheap, can spill to disk), then builds title lists only for the pairs kept.
COLLABORATIONS_QUERY = f"""
    WITH pair_titles AS (               -- one row per title a site person shared with someone
        SELECT person.nid, collaborator.nid AS collaborator_nid, person.tid
        FROM site_people
        JOIN marts.individual_project person USING (nid)
        JOIN marts.individual_project collaborator
          ON collaborator.tid = person.tid AND collaborator.nid <> person.nid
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
               json_array({nameOrId('collaborator_name.primaryName', 'strongest.collaborator_nid')},
                          strongest.collaborator_nid, {PIXEL_X}, {PIXEL_Y}, strongest.shared_count,
                          titles_per_pair.shared_titles) AS entry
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
    SELECT nid % $buckets AS bucket_number,
           json_group_object(nid::VARCHAR, collaborators) AS people_in_bucket
    FROM per_person
    GROUP BY bucket_number
"""


def exportCollaborations(connection, frame: MapFrame, site_people: pd.DataFrame) -> None:
    with stage("4/4 collaborations"), console.status("finding each person's strongest collaborators…"):
        connection.execute("SET preserve_insertion_order = false")         # less memory for big joins
        connection.execute(f"SET temp_directory = '{SPILL_DIRECTORY}'")    # where DuckDB spills what doesn't fit
        connection.register("site_people", site_people[["nid"]])
        buckets = connection.execute(COLLABORATIONS_QUERY, {
            **frame.queryParameters(),
            "titles": TITLES_PER_COLLABORATION,
            "collaborators": COLLABORATORS_PER_PERSON,
            "buckets": COLLABORATION_BUCKETS,
        }).fetchall()

        output_folder = SITE_DIR / "collaborations"
        shutil.rmtree(output_folder, ignore_errors=True)
        output_folder.mkdir()
        for bucket_number, people_in_bucket in buckets:
            (output_folder / f"{bucket_number}.json").write_text(people_in_bucket)
        (SITE_DIR / "map_info.json").write_text(json.dumps({"collaboration_buckets": COLLABORATION_BUCKETS}))
    console.print(f"   collaborators for {len(site_people):,} people in {len(buckets)} files")