"""
Clock letters layout calculations.

Functions for calculating letter positions in the grid.
Rows = letters, Columns = colors.
"""

# Import from shared - clock_letters uses edge-to-edge column layout
from ..shared.layout import calculate_row_positions as _calculate_row_positions
from ..shared.layout import calculate_column_positions as _calculate_column_positions
from .config import get_margin_x, get_margin_y

__all__ = ['calculate_row_positions', 'calculate_column_positions']


def calculate_row_positions(
    screen_top: float,
    screen_bottom: float,
    num_rows: int
):
    """Y positions for each letter row, inset from top/bottom edges."""
    margin_y = get_margin_y()
    return _calculate_row_positions(
        screen_top + margin_y,
        screen_bottom - margin_y,
        num_rows,
    )


def calculate_column_positions(
    screen_left: float,
    screen_right: float,
    num_cols: int
):
    """X positions for each color column, inset from left/right edges."""
    margin_x = get_margin_x()
    return _calculate_column_positions(
        screen_left + margin_x,
        screen_right - margin_x,
        num_cols,
        edge_to_edge=True,
    )
