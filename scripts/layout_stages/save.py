"""Stage 5: write the final positions to marts.layout."""

import duckdb
import numpy as np
import pandas as pd
from common import DB_PATH, stage
from layout_stages.settings import CHECKPOINT_PATH


def saveLayout(original_ids: np.ndarray, positions: np.ndarray) -> None:
    layout_table = pd.DataFrame(
        {"vid": original_ids, "x": positions[:, 0], "y": positions[:, 1]}
    )
    layout_table = layout_table.astype({"vid": "int32", "x": "float32", "y": "float32"})
    with stage("5/5 save"), duckdb.connect(str(DB_PATH)) as connection:
        connection.register("layout_table", layout_table)
        connection.execute(
            "CREATE OR REPLACE TABLE marts.layout AS SELECT * FROM layout_table"
        )
    CHECKPOINT_PATH.unlink(missing_ok=True)
