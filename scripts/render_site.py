"""
Render the laid-out graph into the static site: map image, legend, individuals data and tiles.
Settings from map.toml

Run with:  make map   (after make layout!!!)
"""

import json
import shutil
from dataclasses import dataclass

import datashader as ds
import datashader.transfer_functions as tf
import duckdb
import numpy as np
import pandas as pd
import pyvips
from common import CONFIG, DATA_DIR, DB_PATH, SITE_DIR, console, progress

SETTINGS = CONFIG["render"]
IMAGE_SIZE_PIXELS = SETTINGS["image_size_pixels"]
PEOPLE_IN_SITE_DATA = SETTINGS["people_in_site_data"]
EDGE_CHUNK_VECTORS = SETTINGS["edge_chunk_vectors"]
TILE_QUALITY = SETTINGS["tile_quality"]
LENGTH_CLASSES = SETTINGS["length_classes"]
LENGTH_QUANTILES = SETTINGS["length_quantiles"]
LENGTH_COLOURS = SETTINGS["length_colours"]
MAP_PATH = DATA_DIR / "map.png"

if len(LENGTH_QUANTILES) != len(LENGTH_CLASSES) - 1:
    raise SystemExit(
        "map.toml: length_quantiles needs exactly one fewer entry than length_classes"
    )

EDGE_SEGMENTS_QUERY = """
    SELECT individual_position.x AS x0, individual_position.y AS y0,
           project_position.x    AS x1, project_position.y    AS y1,
           sqrt(power(project_position.x - individual_position.x, 2)
              + power(project_position.y - individual_position.y, 2)) AS edge_length
    FROM marts.individual_project credit
    JOIN marts.vertices individual_vertex ON individual_vertex.kind = 'individual' AND individual_vertex.imdb_id = credit.nid
    JOIN marts.vertices project_vertex    ON project_vertex.kind    = 'project'    AND project_vertex.imdb_id    = credit.tid
    JOIN marts.layout individual_position ON individual_position.vid = individual_vertex.vid
    JOIN marts.layout project_position    ON project_position.vid    = project_vertex.vid
"""

TOP_INDIVIDUALS_QUERY = """
    SELECT COALESCE(individual_name.primaryName, 'nm' || lpad(vertex.imdb_id::VARCHAR, 7, '0')) AS name,
           vertex.imdb_id AS nid,
           COUNT(*)       AS titles,
           CAST((vertex_position.x - $left) / $side * $size AS INTEGER) AS px,
           CAST(($top - vertex_position.y)  / $side * $size AS INTEGER) AS py
    FROM marts.vertices vertex
    JOIN marts.layout vertex_position USING (vid)
    JOIN marts.individual_project credit ON credit.nid = vertex.imdb_id
    LEFT JOIN staging.name_basics individual_name ON individual_name.nid = vertex.imdb_id
    WHERE vertex.kind = 'individual'
    GROUP BY ALL
    ORDER BY titles DESC
    LIMIT $limit
"""


@dataclass
class MapFrame:
    """The square area of layout space that becomes the image (shared by edges and individuals)."""

    left: float
    top: float
    side: float

    @classmethod
    def around(cls, connection) -> "MapFrame":
        min_x, max_x, min_y, max_y = connection.execute(
            "SELECT MIN(x), MAX(x), MIN(y), MAX(y) FROM marts.layout"
        ).fetchone()
        side = max(max_x - min_x, max_y - min_y) * 1.02  # 2% margin
        return cls(
            left=(min_x + max_x - side) / 2, top=(min_y + max_y + side) / 2, side=side
        )

    def canvas(self) -> ds.Canvas:
        return ds.Canvas(
            plot_width=IMAGE_SIZE_PIXELS,
            plot_height=IMAGE_SIZE_PIXELS,
            x_range=(self.left, self.left + self.side),
            y_range=(self.top - self.side, self.top),
        )


def requireLayout(connection) -> None:
    layout_exists = connection.execute("""
        SELECT COUNT(*) FROM duckdb_tables() WHERE schema_name = 'marts' AND table_name = 'layout'
    """).fetchone()[0]
    if not layout_exists:
        raise SystemExit("marts.layout not found. Run `make layout` first.")


def edgeStatistics(connection) -> tuple[int, list[float]]:
    """Number of edges and the edge lengths at the class boundaries, in one pass."""
    edge_count, length_thresholds = connection.execute(f"""
        SELECT COUNT(*), quantile_cont(edge_length, {LENGTH_QUANTILES})
        FROM ({EDGE_SEGMENTS_QUERY})
    """).fetchone()
    return edge_count, length_thresholds


def classifyEdgeLengths(
    edge_chunk: pd.DataFrame, length_thresholds: list[float]
) -> pd.DataFrame:
    """Add a categorical length_class column (short / medium / long ...) to a chunk of edges."""
    class_index = np.searchsorted(
        length_thresholds, edge_chunk["edge_length"].to_numpy()
    )
    edge_chunk["length_class"] = pd.Categorical.from_codes(
        class_index, categories=LENGTH_CLASSES
    )
    return edge_chunk


def drawEdgeDensity(connection, frame: MapFrame):
    """How many edges of each length class cross each pixel, streaming the edges in chunks."""
    with console.status("measuring edges…"):
        edge_count, length_thresholds = edgeStatistics(connection)
    canvas = frame.canvas()
    density = None
    with progress() as progress_bar:
        task = progress_bar.add_task("1/4 draw edges", total=edge_count)
        connection.execute(EDGE_SEGMENTS_QUERY)
        while not (
            edge_chunk := connection.fetch_df_chunk(
                vectors_per_chunk=EDGE_CHUNK_VECTORS
            )
        ).empty:
            edge_chunk = classifyEdgeLengths(edge_chunk, length_thresholds)
            chunk_density = canvas.line(
                edge_chunk,
                x=["x0", "x1"],
                y=["y0", "y1"],
                axis=1,
                agg=ds.by("length_class", ds.count()),
            )
            if density is None:
                density = chunk_density
            else:
                density.data += chunk_density.data
            progress_bar.update(task, advance=len(edge_chunk))
    return density


def saveMapImage(density) -> None:
    """Blend the length-class colours by density, save the image and the legend for the site."""
    with console.status("2/4 colouring the map…"):
        colour_of_class = dict(zip(LENGTH_CLASSES, LENGTH_COLOURS))
        map_image = tf.set_background(
            tf.shade(density, color_key=colour_of_class, how="eq_hist", min_alpha=60),
            "black",
        )
        map_image.to_pil().convert("RGB").save(MAP_PATH)

        SITE_DIR.mkdir(exist_ok=True)
        map_info = {
            "length_classes": LENGTH_CLASSES,
            "length_colours": LENGTH_COLOURS,
            "length_quantiles": LENGTH_QUANTILES,
        }
        (SITE_DIR / "map_info.json").write_text(json.dumps(map_info))
    console.print(f"[green]✓[/] 2/4 {MAP_PATH.name} + map_info.json")


def exportTopIndividuals(connection, frame: MapFrame) -> None:
    """The most connected individuals, with their position in image pixels, for labels/search/click."""
    with console.status("3/4 exporting individuals…"):
        top_individuals = connection.execute(
            TOP_INDIVIDUALS_QUERY,
            {
                "left": frame.left,
                "top": frame.top,
                "side": frame.side,
                "size": IMAGE_SIZE_PIXELS,
                "limit": PEOPLE_IN_SITE_DATA,
            },
        ).df()
        columns = {
            column: top_individuals[column].tolist()
            for column in top_individuals.columns
        }
        (SITE_DIR / "people.json").write_text(
            json.dumps(columns, separators=(",", ":"))
        )
    console.print(f"[green]✓[/] 3/4 people.json ({len(top_individuals):,} individuals)")


def cutTiles() -> None:
    """Split the map into a zoom pyramid of small tiles for the viewer."""
    shutil.rmtree(SITE_DIR / "tiles_files", ignore_errors=True)
    map_for_tiling = pyvips.Image.new_from_file(str(MAP_PATH))
    map_for_tiling.set_progress(True)
    with progress() as progress_bar:
        task = progress_bar.add_task("4/4 tiles", total=100)
        map_for_tiling.signal_connect(
            "eval",
            lambda _image, status: progress_bar.update(task, completed=status.percent),
        )
        map_for_tiling.dzsave(
            str(SITE_DIR / "tiles"), suffix=f".webp[Q={TILE_QUALITY}]"
        )
        progress_bar.update(task, completed=100)


def main() -> None:
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        requireLayout(connection)
        frame = MapFrame.around(connection)
        saveMapImage(drawEdgeDensity(connection, frame))
        exportTopIndividuals(connection, frame)
    cutTiles()
    console.print("\n[bold green]Site data ready.[/] Next: [bold]make preview[/]")


if __name__ == "__main__":
    main()
