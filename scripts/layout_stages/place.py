"""Stage 3: place every other vertex next to one already placed neighbour, its anchor."""
import numpy as np

from common import CONFIG, progress, stage

PLACEMENT_SCATTER = CONFIG["layout"]["placement_scatter"]


def anchorOfEachReachedVertex(directed_edges: np.ndarray, is_placed: np.ndarray,
                              core_number: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Unplaced vertices with a placed neighbour, and for each, its placed neighbour with the highest coreness.

    One anchor instead of the average of all placed neighbours: an average puts someone who works in two groups
    in the empty space between them, and millions of such vertices fill every gap until the map is one blob.
    """
    frontier = directed_edges[is_placed[directed_edges[:, 0]] & ~is_placed[directed_edges[:, 1]]]
    placed_neighbour, unplaced_vertex = frontier[:, 0], frontier[:, 1]
    order = np.lexsort((-core_number[placed_neighbour], unplaced_vertex))   # by vertex, densest neighbour first
    reached, first_of_each = np.unique(unplaced_vertex[order], return_index=True)
    return reached, placed_neighbour[order][first_of_each]


def placeRemainingVertices(edges: np.ndarray, positions: np.ndarray, is_placed: np.ndarray,
                           core_number: np.ndarray) -> np.ndarray:
    """Ring by ring outward: each vertex goes next to its anchor, plus a little scatter."""
    directed_edges = np.vstack([edges, edges[:, ::-1]])      # every edge in both directions
    random_generator = np.random.default_rng(0)

    with stage("3/4 place"), progress() as progress_bar:
        task = progress_bar.add_task("3/4 place", total=len(positions), completed=int(is_placed.sum()))
        while not is_placed.all():
            reached, anchor = anchorOfEachReachedVertex(directed_edges, is_placed, core_number)
            if len(reached) == 0:
                raise RuntimeError("graph is not connected; some vertices can never be placed")
            positions[reached] = positions[anchor] + random_generator.normal(scale=PLACEMENT_SCATTER,
                                                                             size=(len(reached), 2))
            is_placed[reached] = True
            progress_bar.update(task, completed=int(is_placed.sum()))
    return positions