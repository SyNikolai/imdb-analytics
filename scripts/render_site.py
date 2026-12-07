"""
Render the laid-out graph into the static site:

  1/4 map image       individuals coloured by the dense region they belong to (titles shape the layout, not drawn)
  2/4 tiles           zoom pyramid of the map image
  3/4 people          the most connected individuals, for labels, search and click
  4/4 collaborations  each of those people's strongest collaborators, in bucket files

Settings in map.toml (or the file named in MAP_CONFIG). Run with:  make map   (after make layout)
"""
import duckdb

from common import console
from imdb_analytics.paths import DB_PATH
from render_stages.collaborations import exportCollaborations
from render_stages.frame import loadFrame
from render_stages.map_image import cutTiles, drawMap
from render_stages.people import exportTopIndividuals


def main() -> None:
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        frame = loadFrame(connection)
        cutTiles(drawMap(connection, frame))
        exportCollaborations(connection, frame, exportTopIndividuals(connection, frame))
    console.print("\n[bold green]Site data ready.[/] Next: [bold]make preview[/]")


if __name__ == "__main__":
    main()