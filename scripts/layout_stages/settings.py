"""Layout settings from map.toml (or the file named in MAP_CONFIG)."""

from common import CONFIG, DATA_DIR

SETTINGS = CONFIG["layout"]
SKELETON_MAX_VERTICES = SETTINGS["skeleton_max_vertices"]
SKELETON_ITERATIONS = SETTINGS["skeleton_iterations"]
REFINE_TOTAL_ITERATIONS = SETTINGS["refine_total_iterations"]
REFINE_ITERATIONS_PER_CHUNK = SETTINGS["refine_iterations_per_chunk"]
PLACEMENT_SCATTER = SETTINGS["placement_scatter"]
FORCEATLAS2_SETTINGS = SETTINGS["forceatlas2"]
CHECKPOINT_PATH = DATA_DIR / "layout_checkpoint.npz"
