"""Layout settings from map.toml (or the file named in MAP_CONFIG)."""

from common import CONFIG, DATA_DIR

SETTINGS = CONFIG["layout"]
SKELETON_MAX_VERTICES = SETTINGS["skeleton_max_vertices"]
REFINE_TOTAL_ITERATIONS = SETTINGS["refine_total_iterations"]
REFINE_ITERATIONS_PER_CHUNK = SETTINGS["refine_iterations_per_chunk"]
REFINE_START_TEMPERATURE = SETTINGS["refine_start_temperature"]
PLACEMENT_SCATTER = SETTINGS["placement_scatter"]
CHECKPOINT_PATH = DATA_DIR / "layout_checkpoint.npz"
