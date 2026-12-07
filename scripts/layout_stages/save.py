"""Stage 4: write the final positions to marts.layout."""
import duckdb
import numpy as np
import pandas as pd

from common import stage
from imdb_analytics.paths import DB_PATH


def saveLayout(original_ids: np.ndarray, positions: np.ndarray) -> None:
    layout_table = pd.DataFrame({
        "vid": original_ids.astype(np.int32),
        "x": positions[:, 0].astype(np.float32),
        "y": positions[:, 1].astype(np.float32),
    })
    with stage("4/4 save"), duckdb.connect(str(DB_PATH)) as connection:
        connection.register("layout_table", layout_table)
        connection.execute("CREATE OR REPLACE TABLE marts.layout AS SELECT * FROM layout_table")