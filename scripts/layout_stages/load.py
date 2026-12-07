"""Stage 1: read the bipartite graph from DuckDB, keep its largest component, compute core numbers."""
import duckdb
import igraph as ig
import numpy as np

from common import console, stage
from imdb_analytics.paths import DB_PATH
from layout_stages.graph_tools import largestComponent, subgraphEdges

EDGES_QUERY = """
    SELECT individual_vertex.vid AS individual_vertex_id,
           project_vertex.vid    AS project_vertex_id
    FROM marts.individual_project credit
    JOIN marts.vertices individual_vertex ON individual_vertex.kind = 'individual' AND individual_vertex.imdb_id = credit.nid
    JOIN marts.vertices project_vertex    ON project_vertex.kind    = 'project'    AND project_vertex.imdb_id    = credit.tid
"""


def readEdges() -> tuple[int, np.ndarray]:
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        vertex_count = connection.execute("SELECT COUNT(*) FROM marts.vertices").fetchone()[0]
        columns = connection.execute(EDGES_QUERY).fetchnumpy()
    edges = np.column_stack([columns["individual_vertex_id"], columns["project_vertex_id"]])
    return vertex_count, edges.astype(np.int32)


def loadGraph() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Original ids and edges of the largest connected component, and every vertex's k-core number."""
    with stage("1/4 load"), console.status("reading the graph from DuckDB…"):
        vertex_count, all_edges = readEdges()
        original_ids, edges = subgraphEdges(all_edges, largestComponent(all_edges, vertex_count))
        core_number = np.asarray(ig.Graph(n=len(original_ids), edges=edges).coreness())
    console.print(f"   {len(original_ids):,} vertices, {len(edges):,} edges")
    return original_ids, edges, core_number