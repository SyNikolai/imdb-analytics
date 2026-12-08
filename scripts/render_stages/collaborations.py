"""Stage 4: each site person's strongest collaborators, in bucket files the viewer loads on demand."""
import json
import shutil
from pathlib import Path

import pandas as pd

from common import CONFIG, console, stage
from imdb_analytics.paths import DATA_DIR, SITE_DIR
from render_stages.frame import PIXEL_X, PIXEL_Y, MapFrame
from render_stages.people import nameOrId

SETTINGS = CONFIG["render"]
COLLABORATIONS_QUERY = (Path(__file__).with_name("sql") / "collaborations.sql").read_text().format(
    collaborator_name=nameOrId("collaborator_name.primaryName", "strongest.collaborator_nid"),
    pixel_x=PIXEL_X, pixel_y=PIXEL_Y)


def exportCollaborations(connection, frame: MapFrame, site_people: pd.DataFrame) -> None:
    with stage("4/4 collaborations") as result, console.status("finding each person's strongest collaborators…"):
        connection.execute("SET preserve_insertion_order = false")                  # less memory for big joins
        connection.execute(f"SET temp_directory = '{DATA_DIR / 'duckdb_temp'}'")    # where DuckDB spills to disk
        connection.register("site_people", site_people[["nid"]])
        buckets = connection.execute(COLLABORATIONS_QUERY, {
            **frame.queryParameters(),
            "titles": SETTINGS["titles_per_collaboration"],
            "collaborators": SETTINGS["collaborators_per_person"],
            "buckets": SETTINGS["collaboration_buckets"],
        }).fetchall()

        output_folder = SITE_DIR / "collaborations"
        shutil.rmtree(output_folder, ignore_errors=True)
        output_folder.mkdir()
        for bucket_number, people_in_bucket in buckets:
            (output_folder / f"{bucket_number}.json").write_text(people_in_bucket)
        (SITE_DIR / "map_info.json").write_text(json.dumps({"collaboration_buckets": SETTINGS["collaboration_buckets"]}))
        result.detail = f"{len(site_people):,} people in {len(buckets)} files"