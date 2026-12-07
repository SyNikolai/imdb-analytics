"""Graph helpers on plain edge arrays (NumPy/SciPy)."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def subgraphEdges(edges: np.ndarray, keep_vertex: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Edges between the kept vertices, renumbered 0..k-1, and the original id of each kept vertex."""
    kept_ids = np.flatnonzero(keep_vertex)
    new_id = np.full(len(keep_vertex), -1, dtype=np.int32)
    new_id[kept_ids] = np.arange(len(kept_ids), dtype=np.int32)
    return kept_ids, new_id[edges[keep_vertex[edges[:, 0]] & keep_vertex[edges[:, 1]]]]


def largestComponent(edges: np.ndarray, vertex_count: int) -> np.ndarray:
    """True for every vertex in the largest connected component."""
    adjacency = coo_matrix((np.ones(len(edges), dtype=np.int8), (edges[:, 0], edges[:, 1])),
                           shape=(vertex_count, vertex_count))
    _, component_of_vertex = connected_components(adjacency, directed=False)
    return component_of_vertex == np.bincount(component_of_vertex).argmax()


def connectedCoreMask(edges: np.ndarray, core_number: np.ndarray, minimum_core: int) -> np.ndarray:
    """True for the vertices in the largest connected piece of the k-core with k = minimum_core."""
    core_ids, core_edges = subgraphEdges(edges, core_number >= minimum_core)
    mask = np.zeros(len(core_number), dtype=bool)
    mask[core_ids[largestComponent(core_edges, len(core_ids))]] = True
    return mask


def meanEdgeLength(positions: np.ndarray, edges: np.ndarray) -> float:
    return float(np.linalg.norm(positions[edges[:, 0]] - positions[edges[:, 1]], axis=1).mean())