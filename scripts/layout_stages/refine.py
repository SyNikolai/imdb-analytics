"""Stage 4: ForceAtlas2 refinement of the full layout, checkpointed in chunks."""
import numpy as np
from common import progress, stage
from layout_stages.checkpoint import saveCheckpoint
from layout_stages.forceatlas import forceAtlas
from layout_stages.graph_tools import symmetricAdjacency
from layout_stages.settings import REFINE_ITERATIONS_PER_CHUNK, REFINE_TOTAL_ITERATIONS


def refineLayout(edges: np.ndarray, vertex_count: int, positions: np.ndarray,
                 completed_iterations: int) -> np.ndarray:
    """Relax the whole layout, saving a checkpoint after every chunk of iterations."""
    if completed_iterations >= REFINE_TOTAL_ITERATIONS:
        return positions

    adjacency = symmetricAdjacency(edges, vertex_count)
    
    with stage("4/5 refine"), progress() as progress_bar:
        task = progress_bar.add_task("4/5 refine", total=REFINE_TOTAL_ITERATIONS, completed=completed_iterations)
        while completed_iterations < REFINE_TOTAL_ITERATIONS:
            chunk_iterations = min(REFINE_ITERATIONS_PER_CHUNK, REFINE_TOTAL_ITERATIONS - completed_iterations)
            positions = forceAtlas(adjacency, positions, chunk_iterations, progress_bar, task)
            completed_iterations += chunk_iterations
            saveCheckpoint(positions, completed_iterations)
    return positions