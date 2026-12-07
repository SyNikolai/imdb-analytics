"""
Compute a 2D position for every vertex of the collaboration graph.

  1/4 load      the bipartite graph from DuckDB (largest connected component) and k-core numbers
  2/4 skeleton  DrL layout of the dense core
  3/4 place     everyone else, ring by ring outward, at the average of their placed neighbours
  4/4 save      positions to marts.layout

Settings in map.toml.
 
To run:  make layout
"""
from common import console
from layout_stages.load import loadGraph
from layout_stages.place import placeRemainingVertices
from layout_stages.save import saveLayout
from layout_stages.skeleton import layoutSkeleton


def main() -> None:
    original_ids, edges, core_number = loadGraph()
    positions, is_placed = layoutSkeleton(edges, core_number)
    positions = placeRemainingVertices(edges, positions, is_placed)
    saveLayout(original_ids, positions)
    console.print("\n[bold green]Layout done.[/] Next: [bold]make map[/]")


if __name__ == "__main__":
    main()