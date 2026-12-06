"""Stage 3: place every other vertex next to its already placed neighbours."""

import numpy as np
from common import progress, stage
from layout_stages.settings import PLACEMENT_SCATTER


def averageOfPlacedNeighbours(
    directed_edges: np.ndarray, positions: np.ndarray, is_placed: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Which unplaced vertices have a placed neighbour, and the mean position of those neighbours."""
    frontier = directed_edges[
        is_placed[directed_edges[:, 0]] & ~is_placed[directed_edges[:, 1]]
    ]
    source, target = frontier[:, 0], frontier[:, 1]
    vertex_count = len(positions)

    neighbour_count = np.bincount(target, minlength=vertex_count)
    position_sum = np.column_stack(
        [
            np.bincount(target, weights=positions[source, axis], minlength=vertex_count)
            for axis in (0, 1)
        ]
    )
    reached = neighbour_count > 0
    return reached, position_sum[reached] / neighbour_count[reached, None]


def placeRemainingVertices(
    edges: np.ndarray, positions: np.ndarray, is_placed: np.ndarray
) -> np.ndarray:
    """Ring by ring outward from the skeleton -> each vertex goes to the average of its placed neighbours."""
    directed_edges = np.vstack([edges, edges[:, ::-1]])  # every edge in both directions
    random_generator = np.random.default_rng(0)

    with stage("3/5 place"), progress() as progress_bar:
        task = progress_bar.add_task(
            "3/5 place", total=len(positions), completed=int(is_placed.sum())
        )
        while not is_placed.all():
            reached, average = averageOfPlacedNeighbours(
                directed_edges, positions, is_placed
            )
            if not reached.any():
                raise RuntimeError(
                    "graph is not connected; some vertices can never be placed"
                )
            positions[reached] = average + random_generator.normal(
                scale=PLACEMENT_SCATTER, size=average.shape
            )
            is_placed |= reached
            progress_bar.update(task, completed=int(is_placed.sum()))
    return positions
