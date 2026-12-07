"""Stage 4: each site person's strongest collaborators, in bucket files the viewer loads on demand."""
import json
import shutil

import pandas as pd

from common import CONFIG, console, stage
from imdb_analytics.paths import SITE_DIR
from render_stages.frame import PIXEL_X, PIXEL_Y, MapFrame
from render_stages.people import nameOrId

SETTINGS = CONFIG["render"]
COLLABORATORS_PER_PERSON = SETTINGS["collaborators_per_person"]
TITLES_PER_COLLABORATION = SETTINGS["titles_per_collaboration"]
COLLABORATION_BUCKETS = SETTINGS["collaboration_buckets"]

# One row per bucket file, as JSON: {"<nid>": [[name, nid, px, py, together, [[title, year], ...]], ...]}
COLLABORATIONS_QUERY = f"""
    WITH pairs AS (
        SELECT person.nid AS nid, collaborator.nid AS collaborator_nid,
               title.primaryTitle AS title, CAST(title.startYear AS VARCHAR) AS year
        FROM site_people
        JOIN marts.individual_project person USING (nid)
        JOIN marts.individual_project collaborator
          ON collaborator.tid = person.tid AND collaborator.nid <> person.nid
        LEFT JOIN staging.title_basics title ON title.tid = person.tid
    ),
    together AS (
        SELECT nid, collaborator_nid,
               COUNT(*)                          AS shared_count,
               list([title, year] ORDER BY year) AS shared_titles
        FROM pairs
        GROUP BY nid, collaborator_nid
    ),
    ranked AS (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY nid ORDER BY shared_count DESC, collaborator_nid) AS collaborator_rank
        FROM together
    ),
    collaborator_entries AS (
        SELECT ranked.nid, ranked.collaborator_rank,
               json_array({nameOrId('collaborator_name.primaryName', 'ranked.collaborator_nid')},
                          ranked.collaborator_nid, {PIXEL_X}, {PIXEL_Y}, ranked.shared_count,
                          list_slice(ranked.shared_titles, 1, $titles)) AS entry
        FROM ranked
        JOIN marts.vertices collaborator_vertex
          ON collaborator_vertex.kind = 'individual' AND collaborator_vertex.imdb_id = ranked.collaborator_nid
        JOIN marts.layout layout_position ON layout_position.vid = collaborator_vertex.vid
        LEFT JOIN staging.name_basics collaborator_name ON collaborator_name.nid = ranked.collaborator_nid
        WHERE ranked.collaborator_rank <= $collaborators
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