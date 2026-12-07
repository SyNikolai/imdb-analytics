"""Small graph helpers shared by the stages."""

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import connected_components


def subgraphEdges(
    edges: np.ndarray, keep_vertex: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Edges between the kept vertices, renumbered 0..k-1, and the original id of each kept vertex."""
    kept_ids = np.flatnonzero(keep_vertex)
    new_id = np.full(len(keep_vertex), -1, dtype=np.int32)
    new_id[kept_ids] = np.arange(len(kept_ids), dtype=np.int32)
    return kept_ids, new_id[edges[keep_vertex[edges[:, 0]] & keep_vertex[edges[:, 1]]]]


def largestComponent(edges: np.ndarray, vertex_count: int) -> np.ndarray:
    """True for every vertex in the largest connected component."""
    adjacency = coo_matrix(
        (np.ones(len(edges), dtype=np.int8), (edges[:, 0], edges[:, 1])),
        shape=(vertex_count, vertex_count),
    )
    _, component_of_vertex = connected_components(adjacency, directed=False)
    return component_of_vertex == np.bincount(component_of_vertex).argmax()


def meanEdgeLength(positions: np.ndarray, edges: np.ndarray) -> float:
    return float(
        np.linalg.norm(positions[edges[:, 0]] - positions[edges[:, 1]], axis=1).mean()
    )

def symmetricAdjacency(edges: np.ndarray, vertex_count: int) -> csr_matrix:
    """Sparse adjacency matrix with both directions of every edge, as ForceAtlas2 expects."""
    rows = np.concatenate([edges[:, 0], edges[:, 1]])
    columns = np.concatenate([edges[:, 1], edges[:, 0]])
    weights = np.ones(len(rows), dtype=np.float32)
    return coo_matrix((weights, (rows, columns)), shape=(vertex_count, vertex_count)).tocsr()