"""Stage 2: lay out the dense core of the network with ForceAtlas2."""
import igraph as ig
import numpy as np
from common import progress, stage
from layout_stages.forceatlas import forceAtlas
from layout_stages.graph_tools import (
    largestComponent,
    meanEdgeLength,
    subgraphEdges,
    symmetricAdjacency,
)
from layout_stages.settings import SKELETON_ITERATIONS, SKELETON_MAX_VERTICES


def minimumCoreNumber(core_number: np.ndarray) -> int:
    """The smallest k whose k-core still fits within SKELETON_MAX_VERTICES."""
    vertices_at_or_above = np.bincount(core_number)[::-1].cumsum()[::-1]
    small_enough = vertices_at_or_above <= SKELETON_MAX_VERTICES
    return int(np.argmax(small_enough)) if small_enough.any() else len(small_enough) - 1


def skeletonVertices(graph: ig.Graph, edges: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ids (in the full graph) and edges of the skeleton: the k-core, kept to one connected piece."""
    core_number = np.asarray(graph.coreness())
    core_ids, core_edges = subgraphEdges(edges, core_number >= minimumCoreNumber(core_number))
    connected_ids, skeleton_edges = subgraphEdges(core_edges, largestComponent(core_edges, len(core_ids)))
    return core_ids[connected_ids], skeleton_edges


def layoutSkeleton(graph: ig.Graph, edges: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Positions for the skeleton (scaled so an average edge is 1 unit long) and which vertices are placed."""
    with stage("2/5 skeleton"):
        skeleton_ids, skeleton_edges = skeletonVertices(graph, edges)
        adjacency = symmetricAdjacency(skeleton_edges, len(skeleton_ids))
        with progress() as progress_bar:
            task = progress_bar.add_task(f"2/5 skeleton ({len(skeleton_ids):,} vertices)",
                                         total=SKELETON_ITERATIONS)
            coords = forceAtlas(adjacency, None, SKELETON_ITERATIONS, progress_bar, task)

        positions = np.zeros((graph.vcount(), 2))
        positions[skeleton_ids] = coords / meanEdgeLength(coords, skeleton_edges)
        is_placed = np.zeros(graph.vcount(), dtype=bool)
        is_placed[skeleton_ids] = True
    return positions, is_placed