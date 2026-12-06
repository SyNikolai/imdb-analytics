"""Stage 4: force-directed refinement in a worker process, with live progress here."""

import multiprocessing
import queue
import time

import igraph as ig
import numpy as np
from common import formatDuration, progress, stage
from layout_stages.checkpoint import loadCheckpoint, saveCheckpoint
from layout_stages.settings import (
    REFINE_ITERATIONS_PER_CHUNK,
    REFINE_START_TEMPERATURE,
    REFINE_TOTAL_ITERATIONS,
)


def refineChunk(
    graph: ig.Graph, positions: np.ndarray, temperature: float
) -> np.ndarray:
    layout = graph.layout_fruchterman_reingold(
        seed=positions.tolist(),
        niter=REFINE_ITERATIONS_PER_CHUNK,
        start_temp=temperature,
        grid=True,
    )
    return np.asarray(layout.coords)


def refineWorker(
    edges: np.ndarray,
    vertex_count: int,
    positions: np.ndarray,
    completed_iterations: int,
    progress_queue,
) -> None:
    """Runs in its own process; igraph blocks the process it runs in."""
    graph = ig.Graph(n=vertex_count, edges=edges)
    while completed_iterations < REFINE_TOTAL_ITERATIONS:
        temperature = REFINE_START_TEMPERATURE * (
            1 - completed_iterations / REFINE_TOTAL_ITERATIONS
        )
        positions = refineChunk(graph, positions, temperature)
        completed_iterations += REFINE_ITERATIONS_PER_CHUNK
        saveCheckpoint(positions, completed_iterations)
        progress_queue.put(completed_iterations)
    progress_queue.put(None)  # finished


def refineDescription(
    running_seconds: float, chunk_durations: list[float], completed_iterations: int
) -> str:
    """Live status: time spent on the current chunk, and an estimate of the time left."""
    status = f"4/5 refine · chunk running {formatDuration(running_seconds)}"
    if not chunk_durations:
        return status + " · estimating time left…"

    seconds_per_chunk = sum(chunk_durations) / len(chunk_durations)
    chunks_left = -(
        -(REFINE_TOTAL_ITERATIONS - completed_iterations) // REFINE_ITERATIONS_PER_CHUNK
    )  # round up
    seconds_left = seconds_per_chunk * chunks_left - running_seconds
    return status + f" · about {formatDuration(seconds_left)} left"


def refineLayout(
    edges: np.ndarray,
    vertex_count: int,
    positions: np.ndarray,
    completed_iterations: int,
) -> np.ndarray:
    """Force-directed refinement in a worker process, with a live display in this one."""
    if (
        completed_iterations >= REFINE_TOTAL_ITERATIONS
    ):  # nothing to do (e.g. refinement off)
        return positions

    process_context = multiprocessing.get_context("spawn")
    progress_queue = process_context.Queue()
    worker = process_context.Process(
        target=refineWorker,
        args=(edges, vertex_count, positions, completed_iterations, progress_queue),
    )

    with stage("4/5 refine"), progress() as progress_bar:
        task = progress_bar.add_task(
            "4/5 refine", total=REFINE_TOTAL_ITERATIONS, completed=completed_iterations
        )
        worker.start()
        chunk_durations = []
        chunk_start_time = time.perf_counter()
        current_iterations = completed_iterations
        try:
            while True:
                try:
                    finished_iterations = progress_queue.get(timeout=0.5)
                except queue.Empty:
                    if not worker.is_alive():
                        raise RuntimeError("the refinement worker stopped unexpectedly")
                    running_seconds = time.perf_counter() - chunk_start_time
                    progress_bar.update(
                        task,
                        description=refineDescription(
                            running_seconds, chunk_durations, current_iterations
                        ),
                    )
                    continue
                if finished_iterations is None:
                    break
                chunk_durations.append(time.perf_counter() - chunk_start_time)
                current_iterations = finished_iterations
                progress_bar.update(task, completed=finished_iterations)
                chunk_start_time = time.perf_counter()
        finally:
            if worker.is_alive():
                worker.terminate()
            worker.join()

    return loadCheckpoint(vertex_count)[0]  # the worker saved the final positions
