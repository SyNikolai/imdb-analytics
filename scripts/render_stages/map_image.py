"""Stages 1–2: draw the density of individuals and cut it into zoom tiles."""
import shutil

import datashader as ds
import datashader.transfer_functions as tf
import numpy as np
import pyvips

from common import CONFIG, console, progress, stage
from imdb_analytics.paths import SITE_DIR
from render_stages.frame import INDIVIDUAL_POSITIONS, MapFrame

TILE_QUALITY = CONFIG["render"]["tile_quality"]
MAP_COLOURS = ["#1e3a8a", "#60a5fa", "white"]


def drawMap(connection, frame: MapFrame) -> np.ndarray:
    """RGB pixels of the map: how many individuals fall in each pixel, histogram-equalised."""
    with stage("1/4 map image"), console.status("drawing individuals…"):
        individual_positions = connection.execute(INDIVIDUAL_POSITIONS).df()
        density = frame.canvas().points(individual_positions, "x", "y", agg=ds.count())
        shaded = tf.set_background(tf.shade(density, cmap=MAP_COLOURS, how="eq_hist"), "black")
        return np.asarray(shaded.to_pil().convert("RGB"))


def cutTiles(map_pixels: np.ndarray) -> None:
    """Split the map into a pyramid of small WebP tiles for the viewer, straight from memory."""
    shutil.rmtree(SITE_DIR / "tiles_files", ignore_errors=True)
    SITE_DIR.mkdir(exist_ok=True)
    map_image = pyvips.Image.new_from_array(map_pixels).copy(interpretation="srgb")
    map_image.set_progress(True)
    with stage("2/4 tiles"), progress() as progress_bar:
        task = progress_bar.add_task("2/4 tiles", total=100)
        map_image.signal_connect("eval", lambda _image, status: progress_bar.update(task, completed=status.percent))
        map_image.dzsave(str(SITE_DIR / "tiles"), suffix=f".webp[Q={TILE_QUALITY}]")
        progress_bar.update(task, completed=100)