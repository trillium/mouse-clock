"""
Partial (single-axis) and midpoint targeting for clock letters mode.

Letters are rows (y axis), colors are columns (x axis).

- One axis word (a color or a letter) moves along that axis only; the other
  axis stays at the current pointer position.
- Several words on the same axis land on the midpoint (mean) of them.
- Words on both axes behave exactly like full letter+color targeting.
"""

from typing import List, Optional, Tuple

from .targeting import get_clock_letters_target, get_column_x, get_row_y

Rect = Tuple[float, float, float, float]


def get_axis_target(
    screen_rect: Rect,
    current_pos: Tuple[float, float],
    letters: Optional[List[str]] = None,
    colors: Optional[List[str]] = None,
    directions: Optional[list] = None,
    target_dash: bool = False,
) -> Optional[Tuple[float, float]]:
    """
    Compute the (x, y) target for letters and/or colors.

    Args:
        screen_rect: (left, top, right, bottom) screen bounds
        current_pos: (x, y) pointer position; supplies the axis not targeted
        letters: row words (y axis); several average to their midpoint
        colors: column words (x axis); several average to their midpoint
        directions: forwarded to full targeting only
        target_dash: forwarded to full targeting only

    Returns:
        (x, y), or None when neither letters nor colors were given.
    """
    letters = letters or []
    colors = colors or []

    if letters and colors:
        points = [
            get_clock_letters_target(screen_rect, letter, color, directions, target_dash)
            for letter in letters
            for color in colors
        ]
        return (
            sum(p[0] for p in points) / len(points),
            sum(p[1] for p in points) / len(points),
        )

    cur_x, cur_y = current_pos
    if colors:
        xs = [get_column_x(screen_rect, color) for color in colors]
        return (sum(xs) / len(xs), cur_y)
    if letters:
        ys = [get_row_y(screen_rect, letter) for letter in letters]
        return (cur_x, sum(ys) / len(ys))
    return None
