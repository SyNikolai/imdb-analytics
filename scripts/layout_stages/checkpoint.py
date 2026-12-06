"""Saving and resuming layout progress."""

import os

import numpy as np
from layout_stages.settings import CHECKPOINT_PATH


def saveCheckpoint(positions: np.ndarray, completed_iterations: int) -> None:
    temporary_path = CHECKPOINT_PATH.with_suffix(".tmp.npz")
    np.savez(
        temporary_path,
        positions=positions.astype(np.float32),
        completed_iterations=completed_iterations,
    )
    os.replace(
        temporary_path, CHECKPOINT_PATH
    )  # atomic: Ctrl+C can't leave a broken file


def loadCheckpoint(vertex_count: int) -> tuple[np.ndarray, int] | None:
    """(positions, completed_iterations) from a checkpoint of this same graph, else None."""
    if not CHECKPOINT_PATH.exists():
        return None
    checkpoint = np.load(CHECKPOINT_PATH)
    if checkpoint["positions"].shape[0] != vertex_count:
        return None
    return checkpoint["positions"].astype(np.float64), int(
        checkpoint["completed_iterations"]
    )
