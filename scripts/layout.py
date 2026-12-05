"""
This is the main script to begin drawing the graph; We start by setting up a layout of a determined amount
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
    SELECT person_vertex.vid AS person_vertex_id,
           title_vertex.vid  AS title_vertex_id
    FROM marts.person_title credit
    JOIN marts.vertices person_vertex ON person_vertex.kind = 'person' AND person_vertex.imdb_id = credit.nid
    JOIN marts.vertices title_vertex  ON title_vertex.kind  = 'title'  AND title_vertex.imdb_id  = credit.tid
"""

@contextmanager
def stage(name: str):
    """ Print a ✓ line with the elapsed time when the stage finishes """
    start_time = time.perf_counter()