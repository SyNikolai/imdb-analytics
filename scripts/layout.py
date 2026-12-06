"""
Compute a 2D position for every vertex of the collaboration graph.

Stages: load → skeleton → place → refine → save (each in scripts/layout_stages/).
Stop with Ctrl+C at any time and run again
Settings from map.toml.

Run:  make layout
"""

from common import console
from layout_stages.checkpoint import loadCheckpoint, saveCheckpoint
from layout_stages.load import loadGraph
from layout_stages.place import placeRemainingVertices
from layout_stages.refine import refineLayout
from layout_stages.save import saveLayout
from layout_stages.settings import REFINE_TOTAL_ITERATIONS
from layout_stages.skeleton import layoutSkeleton


def initialPositions(graph, edges):
    """Stages 2 and 3: skeleton first, then everyone else around it."""
    positions, is_placed = layoutSkeleton(graph, edges)
    return placeRemainingVertices(edges, positions, is_placed)


def main() -> None:
    try:
        graph, original_ids, edges = loadGraph()
        vertex_count = graph.vcount()

        resumed = loadCheckpoint(vertex_count)
        if resumed:
            positions, completed_iterations = resumed
            console.print(
                f"[yellow]↻[/] resuming at {completed_iterations}/{REFINE_TOTAL_ITERATIONS} "
                "refinement iterations"
            )
        else:
            positions, completed_iterations = initialPositions(graph, edges), 0
            saveCheckpoint(positions, completed_iterations)

        del graph  # the refine worker builds its own copy
        positions = refineLayout(edges, vertex_count, positions, completed_iterations)
        saveLayout(original_ids, positions)
    except KeyboardInterrupt:
        console.print(
            "\n[yellow]Stopped.[/] Run again to resume from the last checkpoint."
        )
        raise SystemExit(130)
    console.print("\n[bold green]Layout done.[/] Next: [bold]make map[/]")


if __name__ == "__main__":
    main()
