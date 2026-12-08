"""Stages 1–2: draw the individuals (brightness from density, colour from clusters) and cut the image into tiles."""
import shutil

import datashader as ds
import numpy as np
import pyvips
from scipy import ndimage

from common import CONFIG, console, progress, stage
from imdb_analytics.paths import SITE_DIR
from render_stages.clusters import GRID_CELLS, colourField
from render_stages.frame import INDIVIDUAL_POSITIONS, MapFrame

SETTINGS = CONFIG["render"]
ROWS_PER_STRIP = 1024                   # build the image in strips to keep memory low


def linearSteps(output_size: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each output pixel along one axis: the two grid cells around it and how far it is towards the second."""
    position = np.clip((np.arange(output_size) + 0.5) * GRID_CELLS / output_size - 0.5, 0, GRID_CELLS - 1)
    lower = position.astype(int)
    return lower, np.minimum(lower + 1, GRID_CELLS - 1), (position - lower).astype(np.float32)


def colourise(counts: np.ndarray, field: np.ndarray) -> np.ndarray:
    """RGB image: the colour field stretched to full size, lit by the brighter of each pixel's dot and its glow."""
    height, width = counts.shape
    lower, upper, fraction = linearSteps(width)
    field = field[:, lower] * (1 - fraction)[:, None] + field[:, upper] * fraction[:, None]    # 512 × width × 3
    lower_row, upper_row, row_fraction = linearSteps(height)
    glow = ndimage.gaussian_filter(counts.astype(np.float32), SETTINGS["glow_radius_pixels"])
    log_of_densest, log_of_brightest_glow = np.log(max(int(counts.max()), 2)), np.log1p(float(glow.max()))
    minimum, gamma, white_from = SETTINGS["minimum_brightness"], SETTINGS["brightness_gamma"], SETTINGS["white_core_from"]

    image = np.empty((height, width, 3), dtype=np.uint8)
    for first_row in range(0, height, ROWS_PER_STRIP):
        rows = slice(first_row, first_row + ROWS_PER_STRIP)
        colour = field[lower_row[rows]] * (1 - row_fraction[rows])[:, None, None] \
                 + field[upper_row[rows]] * row_fraction[rows][:, None, None]
        level = np.log(np.maximum(counts[rows], 1)).astype(np.float32) / log_of_densest       # 0 … 1
        dot = (minimum + (1 - minimum) * level ** gamma) * (counts[rows] > 0)
        halo = SETTINGS["glow_strength"] * (np.log1p(glow[rows]) / log_of_brightest_glow) ** gamma
        colour += (255 - colour) * np.clip((level - white_from) / (1 - white_from), 0, 1)[..., None]
        image[rows] = np.clip(colour * np.maximum(dot, halo)[..., None], 0, 255)
    return image


def drawMap(connection, frame: MapFrame) -> np.ndarray:
    """RGB pixels of the map: brightness from how many individuals are in and around a pixel, colour from clusters."""
    with stage("1/4 map image") as result, console.status("drawing individuals…"):
        positions = connection.execute(INDIVIDUAL_POSITIONS).df()
        column = ((positions["x"] - frame.left) / frame.side * GRID_CELLS).astype(int).clip(0, GRID_CELLS - 1)
        row = ((frame.top - positions["y"]) / frame.side * GRID_CELLS).astype(int).clip(0, GRID_CELLS - 1)
        people_grid = np.bincount((row * GRID_CELLS + column).to_numpy(), minlength=GRID_CELLS**2) \
                        .reshape(GRID_CELLS, GRID_CELLS).astype(np.float32)
        counts = np.flipud(frame.canvas().points(positions, "x", "y", agg=ds.count()).to_numpy())  # datashader is bottom-up
        result.detail = f"{len(positions):,} individuals, {counts.shape[1]:,} px wide"
        del positions
        return colourise(counts, colourField(people_grid))


def cutTiles(map_pixels: np.ndarray) -> None:
    """Split the map into a pyramid of small WebP tiles for the viewer, straight from memory."""
    shutil.rmtree(SITE_DIR / "tiles_files", ignore_errors=True)
    SITE_DIR.mkdir(exist_ok=True)
    map_image = pyvips.Image.new_from_array(map_pixels).copy(interpretation="srgb")
    map_image.set_progress(True)
    with stage("2/4 tiles"), progress() as progress_bar:
        task = progress_bar.add_task("2/4 tiles", total=100)
        map_image.signal_connect("eval", lambda _image, status: progress_bar.update(task, completed=status.percent))
        # smart_subsample keeps the colour of small details that WebP would otherwise wash out
        map_image.dzsave(str(SITE_DIR / "tiles"), suffix=f".webp[Q={SETTINGS['tile_quality']},smart_subsample=true]")
        progress_bar.update(task, completed=100)