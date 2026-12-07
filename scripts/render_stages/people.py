"""Stage 3: the most connected individuals, for labels, search and click."""
import json

import pandas as pd

from common import CONFIG, console, stage
from imdb_analytics.paths import SITE_DIR
from render_stages.frame import PIXEL_X, PIXEL_Y, MapFrame

PEOPLE_IN_SITE_DATA = CONFIG["render"]["people_in_site_data"]


def nameOrId(name_column: str, nid_column: str) -> str:
    """SQL for the person's name, or their nm-id when IMDb has no name for them."""
    return f"COALESCE({name_column}, 'nm' || lpad({nid_column}::VARCHAR, 7, '0'))"


TOP_INDIVIDUALS_QUERY = f"""
    SELECT {nameOrId('individual_name.primaryName', 'vertex.imdb_id')} AS name,
           vertex.imdb_id AS nid,
           COUNT(*)       AS titles,
           {PIXEL_X}      AS px,
           {PIXEL_Y}      AS py
    FROM marts.vertices vertex
    JOIN marts.layout layout_position USING (vid)
    JOIN marts.individual_project credit ON credit.nid = vertex.imdb_id
    LEFT JOIN staging.name_basics individual_name ON individual_name.nid = vertex.imdb_id
    WHERE vertex.kind = 'individual'
    GROUP BY ALL
    ORDER BY titles DESC
    LIMIT $limit
"""


def exportTopIndividuals(connection, frame: MapFrame) -> pd.DataFrame:
    """Write people.json as one list per column (compact, and fast for the viewer to scan)."""
    with stage("3/4 people"), console.status("exporting the most connected individuals…"):
        top_individuals = connection.execute(
            TOP_INDIVIDUALS_QUERY, {**frame.queryParameters(), "limit": PEOPLE_IN_SITE_DATA}).df()
        (SITE_DIR / "people.json").write_text(
            json.dumps(top_individuals.to_dict(orient="list"), separators=(",", ":")))
    console.print(f"   {len(top_individuals):,} individuals")
    return top_individuals