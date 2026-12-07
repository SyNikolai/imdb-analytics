"""Stage 2: lay out the dense core of the network with DrL."""
import igraph as ig
import numpy as np

from common import CONFIG, progress, stage
from layout_stages.graph_tools import connectedCoreMask, meanEdgeLength, subgraphEdges

SKELETON_MAX_VERTICES = CONFIG["layout"]["skeleton_max_vertices"]


def minimumCoreNumber(core_number: np.ndarray) -> int:
    """The smallest k whose k-core still fits within SKELETON_MAX_VERTICES."""
    vertices_at_or_above = np.bincount(core_number)[::-1].cumsum()[::-1]
    small_enough = vertices_at_or_above <= SKELETON_MAX_VERTICES
    return int(np.argmax(small_enough)) if small_enough.any() else len(small_enough) - 1


def drlLayout(edges: np.ndarray, vertex_count: int, description: str) -> np.ndarray:
    """igraph's DrL layout."""
    graph = ig.Graph(n=vertex_count, edges=edges)
    with progress() as progress_bar:
        task = progress_bar.add_task(description, total=100)

        def showDrlProgress(_message, percent):
            progress_bar.update(task, completed=percent)
            progress_bar.refresh()                     # DrL blocks Python, so redraw from here

        ig.set_progress_handler(showDrlProgress)
        try:
            return np.asarray(graph.layout_drl().coords)
        finally:
            ig.set_progress_handler(None)


def layoutSkeleton(edges: np.ndarray, core_number: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Positions for the skeleton - scaled so an average edge is 1 unit long."""
    with stage("2/4 skeleton"):
        in_skeleton = connectedCoreMask(edges, core_number, minimumCoreNumber(core_number))
        skeleton_ids, skeleton_edges = subgraphEdges(edges, in_skeleton)
        coords = drlLayout(skeleton_edges, len(skeleton_ids), f"2/4 skeleton ({len(skeleton_ids):,} vertices)")

        positions = np.zeros((len(core_number), 2))
        positions[skeleton_ids] = coords / meanEdgeLength(coords, skeleton_edges)
    return positions, in_skeleton