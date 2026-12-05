"""
This is the main script to calculate the graph; We start by setting up a layout of a determined amount
of vertices (defined in the map.toml).

How it is done: We compute the 2D position coordinates of each vertex of the collaboration graph

Stages: load -> skeleton -> place vertices -> refine -> save .

Can quit at any point with Control + C  and resume from that point again with no lost progress

To run: make layout

"""

import os
import time
from contextlib import contextmanager

import duckdb
import igraph as ig
import numpy as np
import pandas as pd

from common import CONFIG, DATA_DIR, DB_PATH, console, progress

SETTINGS = CONFIG["layout"]
SKELETON_MAX_VERTICES = SETTINGS["skeleton_max_vertices"]
REFINE_TOTAL_ITERATIONS = SETTINGS["refine_total_iterations"]
REFINE_ITERATIONS_PER_CHUNK = SETTINGS["refine_iterations_per_chunk"]
REFINE_START_TEMPERATURE = SETTINGS["refine_start_temperature"]
PLACEMENT_SCATTER = SETTINGS["placement_scatter"]
CHECKPOINT_PATH = DATA_DIR / "layout_checkpoint.npz"

EDGES_QUERY = """
    SELECT individual_vertex.vid AS individual_vertex_id,
           project_vertex.vid    AS project_vertex_id
    FROM marts.individual_project credit
    JOIN marts.vertices individual_vertex ON individual_vertex.kind = 'individual' AND individual_vertex.imdb_id = credit.nid
    JOIN marts.vertices project_vertex    ON project_vertex.kind    = 'project'    AND project_vertex.imdb_id    = credit.tid
"""

@contextmanager
def stage(name: str):
    """ Print a ✓ line with the elapsed time when the stage finishes """
    start_time = time.perf_counter()
    yield
    console.print(f"[green]✓[/] {name} [dim]({time.perf_counter() - start_time:,.0f} s)[/]")


###################################################################################################
#
#                              Graph Helpers
#
###################################################################################################

def inducedSubgraph(edges: np.ndarray, keep_vertex: np.ndarray) -> tuple[ig.Graph, np.ndarray, np.ndarray]:
    """Subgraph on the vertices where keep_vertex is True, renumbered 0..k-1.
    Returns the subgraph, the original id of each of its vertices, and its edges."""
    kept_ids = np.flatnonzero(keep_vertex)
    new_id = np.full(len(keep_vertex), -1, dtype=np.int32)
    new_id[kept_ids] = np.arange(len(kept_ids), dtype=np.int32)
    sub_edges = new_id[edges[keep_vertex[edges[:, 0]] & keep_vertex[edges[:, 1]]]]
    return ig.Graph(n=len(kept_ids), edges=sub_edges), kept_ids, sub_edges


def largestComponentMask(graph: ig.Graph) -> np.ndarray:
    """True for every vertex in the largest connected component."""
    component_of_vertex = np.asarray(graph.connected_components().membership)
    return component_of_vertex == np.bincount(component_of_vertex).argmax()


def meanEdgeLength(positions: np.ndarray, edges: np.ndarray) -> float:
    return float(np.linalg.norm(positions[edges[:, 0]] - positions[edges[:, 1]], axis=1).mean())


###################################################################################################
#
#                             Load
#              
###################################################################################################

def readEdges() -> tuple[int, np.ndarray]:
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        vertex_count = connection.execute("SELECT COUNT(*) FROM marts.vertices").fetchone()[0]
        columns = connection.execute(EDGES_QUERY).fetchnumpy()
    edges = np.column_stack([columns["individual_vertex_id"], columns["project_vertex_id"]])
    return vertex_count, edges.astype(np.int32)


def loadGraph() -> tuple[ig.Graph, np.ndarray, np.ndarray]:
    """The largest connected component, with the original id of each vertex and its edges."""
    with stage("1/5 load"), console.status("reading the graph from DuckDB…"):
        vertex_count, edges = readEdges()
        in_main_component = largestComponentMask(ig.Graph(n=vertex_count, edges=edges))
        graph, original_ids, edges = inducedSubgraph(edges, in_main_component)
    console.print(f"   {graph.vcount():,} vertices, {graph.ecount():,} edges")
    return graph, original_ids, edges

###################################################################################################
#
#                             Skeleton
#              
###################################################################################################
def skeletonMask(graph: ig.Graph, edges: np.ndarray) -> np.ndarray:
    """The densest k-core, kept to one connected piece."""
    core_number = np.asarray(graph.coreness())
    vertices_at_or_above = np.bincount(core_number)[::-1].cumsum()[::-1]
    small_enough = vertices_at_or_above <= SKELETON_MAX_VERTICES
    min_core = int(np.argmax(small_enough)) if small_enough.any() else len(small_enough) - 1

    core_graph, core_ids, _ = inducedSubgraph(edges, core_number >= min_core)
    mask = np.zeros(graph.vcount(), dtype=bool)
    mask[core_ids[largestComponentMask(core_graph)]] = True
    return mask


def drlLayout(graph: ig.Graph, description: str) -> np.ndarray:
    """igraph's DrL layout with a live progress bar ."""
    with progress() as progress_bar:
        task = progress_bar.add_task(description, total=None)
        ig.set_progress_handler(
            lambda _message, percent: progress_bar.update(task, total=100, completed=percent))
        try:
            return np.asarray(graph.layout_drl().coords)
        finally:
            ig.set_progress_handler(None)


def layoutSkeleton(graph: ig.Graph, edges: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Positions for the skeleton; Scaling average edge to be 1 unit long"""
    with stage("2/5 skeleton"):
        is_placed = skeletonMask(graph, edges)
        skeleton, skeleton_ids, skeleton_edges = inducedSubgraph(edges, is_placed)
        coords = drlLayout(skeleton, f"2/5 skeleton ({skeleton.vcount():,} vertices)")
        positions = np.zeros((graph.vcount(), 2))
        positions[skeleton_ids] = coords / meanEdgeLength(coords, skeleton_edges)
    return positions, is_placed

###################################################################################################
#
#                             Placing vertices
#              
###################################################################################################

def averageOfPlacedNeighbours(directed_edges: np.ndarray, positions: np.ndarray,
                              is_placed: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Find which unplaced vertices have a placed neighbour, and calculate the mean position of those neighbours."""
    frontier = directed_edges[is_placed[directed_edges[:, 0]] & ~is_placed[directed_edges[:, 1]]]
    source, target = frontier[:, 0], frontier[:, 1]
    vertex_count = len(positions)

    neighbour_count = np.bincount(target, minlength=vertex_count)
    position_sum = np.column_stack([
        np.bincount(target, weights=positions[source, axis], minlength=vertex_count) for axis in (0, 1)
    ])
    reached = neighbour_count > 0
    return reached, position_sum[reached] / neighbour_count[reached, None]


def placeRemainingVertices(edges: np.ndarray, positions: np.ndarray, is_placed: np.ndarray) -> np.ndarray:
    """placing vertices ring by ring outward from the skeleton; each vertex goes to the average of its placed neighbours."""
    directed_edges = np.vstack([edges, edges[:, ::-1]])      # every edge in both directions
    random_generator = np.random.default_rng(0)

    with stage("3/5 place"), progress() as progress_bar:
        task = progress_bar.add_task("3/5 place", total=len(positions), completed=int(is_placed.sum()))
        while not is_placed.all():
            reached, average = averageOfPlacedNeighbours(directed_edges, positions, is_placed)
            if not reached.any():
                raise RuntimeError("graph is not connected; some vertices can never be placed")
            positions[reached] = average + random_generator.normal(scale=PLACEMENT_SCATTER, size=average.shape)
            is_placed |= reached
            progress_bar.update(task, completed=int(is_placed.sum()))
    return positions

###################################################################################################
#
#                             Refining
#              
###################################################################################################

def saveCheckpoint(positions: np.ndarray, completed_iterations: int) -> None:
    temporary_path = CHECKPOINT_PATH.with_suffix(".tmp.npz")
    np.savez(temporary_path, positions=positions.astype(np.float32), completed_iterations=completed_iterations)
    os.replace(temporary_path, CHECKPOINT_PATH)               # atomic: Ctrl+C can't leave a broken file


def loadCheckpoint(vertex_count: int) -> tuple[np.ndarray, int] | None:
    """(positions, completed_iterations) from a checkpoint of this same graph, else None."""
    if not CHECKPOINT_PATH.exists():
        return None
    checkpoint = np.load(CHECKPOINT_PATH)
    if checkpoint["positions"].shape[0] != vertex_count:
        return None
    return checkpoint["positions"].astype(np.float64), int(checkpoint["completed_iterations"])


def refineChunk(graph: ig.Graph, positions: np.ndarray, temperature: float) -> np.ndarray:
    layout = graph.layout_fruchterman_reingold(
        seed=positions.tolist(), niter=REFINE_ITERATIONS_PER_CHUNK, start_temp=temperature, grid=True)
    return np.asarray(layout.coords)


def refineLayout(graph: ig.Graph, positions: np.ndarray, completed_iterations: int) -> np.ndarray:
    """Force-directed refinement in chunks, cooling down over the whole run."""
    with stage("4/5 refine"), progress() as progress_bar:
        task = progress_bar.add_task("4/5 refine", total=REFINE_TOTAL_ITERATIONS, completed=completed_iterations)
        while completed_iterations < REFINE_TOTAL_ITERATIONS:
            temperature = REFINE_START_TEMPERATURE * (1 - completed_iterations / REFINE_TOTAL_ITERATIONS)
            positions = refineChunk(graph, positions, temperature)
            completed_iterations += REFINE_ITERATIONS_PER_CHUNK
            saveCheckpoint(positions, completed_iterations)
            progress_bar.update(task, completed=completed_iterations)
    return positions

###################################################################################################
#
#                             Saving into file
#              
###################################################################################################

def saveLayout(original_ids: np.ndarray, positions: np.ndarray) -> None:
    layout_table = pd.DataFrame({"vid": original_ids, "x": positions[:, 0], "y": positions[:, 1]})
    layout_table = layout_table.astype({"vid": "int32", "x": "float32", "y": "float32"})
    with stage("5/5 save"), duckdb.connect(str(DB_PATH)) as connection:
        connection.register("layout_table", layout_table)
        connection.execute("CREATE OR REPLACE TABLE marts.layout AS SELECT * FROM layout_table")
    CHECKPOINT_PATH.unlink(missing_ok=True)


##################################################################################################

def computeInitialLayout(graph: ig.Graph, edges: np.ndarray) -> np.ndarray:
    positions, is_placed = layoutSkeleton(graph, edges)
    return placeRemainingVertices(edges, positions, is_placed)

def main() -> None:
    try:
        graph, original_ids, edges = loadGraph()
        resumed = loadCheckpoint(graph.vcount())
        if resumed:
            positions, completed_iterations = resumed
            console.print(f"[yellow]↻[/] resuming at {completed_iterations}/{REFINE_TOTAL_ITERATIONS} "
                          "refinement iterations")
        else:
            positions, completed_iterations = computeInitialLayout(graph, edges), 0
            saveCheckpoint(positions, completed_iterations)
        del edges
        saveLayout(original_ids, refineLayout(graph, positions, completed_iterations))
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopped.[/] Run again to resume from the last checkpoint.")
        raise SystemExit(130)
    console.print("\n[bold green]Layout done.[/] Next: [bold]make map[/]")


if __name__ == "__main__":
    main()