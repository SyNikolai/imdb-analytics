"""ForceAtlas2 with progress reported after every iteration."""
import numpy as np
from fa2 import ForceAtlas2
from layout_stages.settings import FORCEATLAS2_SETTINGS
from rich.progress import Progress, TaskID
from scipy.sparse import csr_matrix


def forceAtlas(adjacency: csr_matrix, start_positions: np.ndarray | None, iterations: int,
               progress_bar: Progress, task: TaskID) -> np.ndarray:
    """ForceAtlas2 for a number of iterations, advancing the progress bar after each one.
    start_positions=None starts from random positions."""
    layout_engine = ForceAtlas2(**FORCEATLAS2_SETTINGS, verbose=False)

    def reportIteration(_iteration, _nodes):
        progress_bar.advance(task)
        progress_bar.refresh()

    positions = layout_engine.forceatlas2(adjacency, pos=start_positions, iterations=iterations,
                                          callbacks=[reportIteration])
    return np.asarray(positions, dtype=np.float64)