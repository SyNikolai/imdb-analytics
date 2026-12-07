"""The square of layout space that becomes the map image, and the SQL that places people in it."""
from dataclasses import dataclass

import datashader as ds
import duckdb

from common import CONFIG

IMAGE_SIZE_PIXELS = CONFIG["render"]["image_size_pixels"]
OUTLIER_SHARE = 0.0005      # left out on each side of each axis, so a few far-flung people don't shrink the map

# the map shows people only; projects shape the layout but are not drawn
INDIVIDUAL_POSITIONS = """
    SELECT layout_position.x, layout_position.y
    FROM marts.layout layout_position
    JOIN marts.vertices vertex USING (vid)
    WHERE vertex.kind = 'individual'
"""

#  a layout position in image pixels (y flipped: image rows count down from the top); needs a
# `layout_position` row and the MapFrame parameters. Two decimals keep people in one pixel apart.
PIXEL_X = "ROUND((layout_position.x - $left) / $side * $size, 2)"
PIXEL_Y = "ROUND(($top - layout_position.y) / $side * $size, 2)"


@dataclass
class MapFrame:
    left: float
    top: float
    side: float

    def canvas(self) -> ds.Canvas:
        return ds.Canvas(plot_width=IMAGE_SIZE_PIXELS, plot_height=IMAGE_SIZE_PIXELS,
                         x_range=(self.left, self.left + self.side),
                         y_range=(self.top - self.side, self.top))

    def queryParameters(self) -> dict:
        """Parameters for PIXEL_X and PIXEL_Y."""
        return {"left": self.left, "top": self.top, "side": self.side, "size": IMAGE_SIZE_PIXELS}


def loadFrame(connection: duckdb.DuckDBPyConnection) -> MapFrame:
    """The smallest square around 99.9% of individuals, with a 2% margin."""
    try:
        min_x, max_x, min_y, max_y = connection.execute(f"""
            SELECT quantile_cont(x, {OUTLIER_SHARE}), quantile_cont(x, {1 - OUTLIER_SHARE}),
                   quantile_cont(y, {OUTLIER_SHARE}), quantile_cont(y, {1 - OUTLIER_SHARE})
            FROM ({INDIVIDUAL_POSITIONS})""").fetchone()
    except duckdb.CatalogException:
        raise SystemExit("marts.layout not found. Run `make layout` first.") from None
    side = max(max_x - min_x, max_y - min_y) * 1.02
    return MapFrame(left=(min_x + max_x - side) / 2, top=(min_y + max_y + side) / 2, side=side)