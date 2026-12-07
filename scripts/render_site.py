"""
Render the laid-out graph into the static site:

  1/4 map image       vertex density of the whole layout
  2/4 people          the most connected individuals, for labels, search and click
  3/4 collaborations  each of those people's strongest collaborators, in bucket files
  4/4 tiles           zoom pyramid of the map image

Settings in map.toml.

To run:  make map   (after make layout!!!)
"""

import duckdb

from common import CONFIG, console
from imdb_analytics.paths import DATA_DIR, DB_PATH

SETTINGS = CONFIG["render"]
IMAGE_SIZE_PIXELS = SETTINGS["image_size_pixels"]
PEOPLE_IN_SITE_DATA = SETTINGS["people_in_site_data"]
COLLABORATORS_PER_PERSON = SETTINGS["collaborators_per_person"]
TITLES_PER_COLLABORATION = SETTINGS["titles_per_collaboration"]
COLLABORATION_BUCKETS = SETTINGS["collaboration_buckets"]
TILE_QUALITY = SETTINGS["tile_quality"]
MAP_COLOURS = ["#1e3a8a", "#60a5fa", "white"]
MAP_PATH = DATA_DIR / "map.png"

# a layout position in image pixels (y flipped: image rows count down from the top)
PIXEL_POSITION = """
    ROUND((layout_position.x - $left) / $side * $size, 2) AS px,
    ROUND(($top - layout_position.y)  / $side * $size, 2) AS py"""

def nameOrId(name_column: str, nid_column: str) -> str:
    """SQL for the person's name, or their nm-id when IMDb has no name for them."""
    return f"COALESCE({name_column}, 'nm' || lpad({nid_column}::VARCHAR, 7, '0'))"

# the map shows people only; projects shape the layout but are not drawn
INDIVIDUAL_POSITIONS = """
    SELECT layout_position.x, layout_position.y
    FROM marts.layout layout_position
    JOIN marts.vertices vertex USING (vid)
    WHERE vertex.kind = 'individual'
"""

TOP_INDIVIDUALS_QUERY = f"""
    SELECT {nameOrId('individual_name.primaryName', 'vertex.imdb_id')} AS name,
           vertex.imdb_id AS nid,
           COUNT(*)       AS titles,
           {PIXEL_POSITION}
    FROM marts.vertices vertex
    JOIN marts.layout layout_position USING (vid)
    JOIN marts.individual_project credit ON credit.nid = vertex.imdb_id
    LEFT JOIN staging.name_basics individual_name ON individual_name.nid = vertex.imdb_id
    WHERE vertex.kind = 'individual'
    GROUP BY ALL
    ORDER BY titles DESC
    LIMIT $limit
"""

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
    )
    SELECT ranked.nid,
           ranked.collaborator_nid,
           {nameOrId('collaborator_name.primaryName', 'ranked.collaborator_nid')} AS name,
           {PIXEL_POSITION},
           ranked.shared_count,
           list_slice(ranked.shared_titles, 1, $titles) AS shared_titles
    FROM ranked
    JOIN marts.vertices collaborator_vertex
      ON collaborator_vertex.kind = 'individual' AND collaborator_vertex.imdb_id = ranked.collaborator_nid
    JOIN marts.layout layout_position ON layout_position.vid = collaborator_vertex.vid
    LEFT JOIN staging.name_basics collaborator_name ON collaborator_name.nid = ranked.collaborator_nid
    WHERE ranked.collaborator_rank <= $collaborators
"""



from render_stages.collaborations import exportCollaborations
from render_stages.frame import loadFrame
from render_stages.map_image import cutTiles, drawMap
from render_stages.people import exportTopIndividuals


def main() -> None:
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        frame = loadFrame(connection)
        cutTiles(drawMap(connection, frame))
        site_people = exportTopIndividuals(connection, frame)
        exportCollaborations(connection, frame, site_people)
    console.print("\n[bold green]Site data ready.[/] Next: [bold]make preview[/]")


if __name__ == "__main__":
    main()