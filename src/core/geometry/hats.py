"""Hat target layout (pure; no Talon imports).

One hat per (color, shape), spread evenly over a screen rectangle:
shapes are columns, colors are rows. Shape order matches the SVG files
(sorted by file name), which is the order the hats panel draws them in.
"""

from ..constants import DISPLAY_COLORS, HAT_NAMES
from .grid import grid_points

HAT_MARGIN = 60  # keep hats clear of screen edges / labels

# A bare shape name (no color) lands on this color's row: the first
# (top) row, "black".
DEFAULT_HAT_COLOR = DISPLAY_COLORS[0]


def hat_shape_order():
    """Spoken shape names in column order (SVG file-name order)."""
    return [HAT_NAMES[key] for key in sorted(HAT_NAMES)]


def hat_points(rect, margin=HAT_MARGIN):
    """Return ``points[row][col]`` for rect ``(left, top, width, height)``."""
    left, top, width, height = rect
    return grid_points(
        len(hat_shape_order()), len(DISPLAY_COLORS), left, top, width, height, margin,
    )


def hat_position(rect, shape, color=None, margin=HAT_MARGIN):
    """Absolute (x, y) of a hat, or None for an unknown shape or color.

    ``color`` omitted or empty means DEFAULT_HAT_COLOR.
    """
    color = color or DEFAULT_HAT_COLOR
    shapes = hat_shape_order()
    if shape not in shapes or color not in DISPLAY_COLORS:
        return None
    return hat_points(rect, margin)[DISPLAY_COLORS.index(color)][shapes.index(shape)]
