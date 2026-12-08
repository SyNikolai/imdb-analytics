"""The map's colour: density clusters (the peak each area climbs to) and a smooth colour field over them."""
import colorsys

import numpy as np
from scipy import ndimage

from common import CONFIG, console

SETTINGS = CONFIG["render"]
GRID_CELLS = 512                        # resolution of the grid the clusters and colours are computed on
GOLDEN_RATIO_CONJUGATE = 0.618034       # hue steps of this size never repeat and keep consecutive hues apart
LIGHTNESS_LEVELS = (0.55, 0.68, 0.8)    # cycled as well, so clusters with close hues still look different


def densityClusters(people_grid: np.ndarray) -> np.ndarray:
    """Each grid cell's cluster: the density peak it reaches by always stepping to its densest neighbour.

    Numbered by size: 0 = the cluster holding most people.
    """
    density = np.pad(ndimage.gaussian_filter(people_grid, SETTINGS["cluster_smoothing"]), 1, constant_values=-np.inf)
    neighbourhoods = np.lib.stride_tricks.sliding_window_view(density, (3, 3)).reshape(GRID_CELLS, GRID_CELLS, 9).copy()
    neighbourhoods[..., 4] += 1e-9                                 # on a tie, a cell prefers itself
    step = neighbourhoods.argmax(axis=2)
    rows, columns = np.indices((GRID_CELLS, GRID_CELLS))
    peak = ((rows + step // 3 - 1) * GRID_CELLS + columns + step % 3 - 1).ravel()
    while not np.array_equal(next_peak := peak[peak], peak):       # pointer jumping: climb until every cell is at a peak
        peak = next_peak
    _, cluster = np.unique(peak, return_inverse=True)
    people_per_cluster = np.bincount(cluster, weights=people_grid.ravel())
    console.print(f"   {np.count_nonzero(people_per_cluster):,} density clusters, each with its own colour")
    return np.argsort(np.argsort(-people_per_cluster))[cluster].reshape(GRID_CELLS, GRID_CELLS)


def colourField(people_grid: np.ndarray) -> np.ndarray:
    """Grid of RGB colours: a unique colour per cluster, weighted by people and blurred so neighbours fade together."""
    cluster_grid = densityClusters(people_grid)
    palette = np.array([colorsys.hls_to_rgb((cluster * GOLDEN_RATIO_CONJUGATE) % 1,
                                            LIGHTNESS_LEVELS[cluster % len(LIGHTNESS_LEVELS)], 1.0)
                        for cluster in range(cluster_grid.max() + 1)], dtype=np.float32) * 255
    blending = SETTINGS["colour_blending"]
    colour = ndimage.gaussian_filter(palette[cluster_grid] * people_grid[..., None], (blending, blending, 0))
    return colour / np.maximum(ndimage.gaussian_filter(people_grid, blending), 1e-6)[..., None]