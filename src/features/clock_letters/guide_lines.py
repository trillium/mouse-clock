"""
Guide line drawing for pending partial inputs in the clock letters overlay.

Letter pending  -> horizontal line at that letter's row.
Color pending   -> vertical line at that color's column.
Shape pending   -> horizontal line(s) at row_y + SHAPE_ROW_OFFSETS[shape] * row_spacing.
"""

from typing import List, Optional

from ...core.constants import SHAPE_ROW_OFFSETS
from ...rendering.drawing import draw_line
from ..shared.alpha import apply_alpha


def _draw_guide_lines(
    canvas, left, top, right, bottom,
    row_positions, col_positions,
    letters, colors,
    pending_letter: Optional[List[str]],
    pending_color: Optional[List[str]],
    pending_shape: Optional[str] = None,
):
    """Draw guide lines for pending partial inputs.

    Letter pending  -> horizontal line at that letter's row.
    Color pending   -> vertical line at that color's column.
    Shape pending   -> horizontal line(s) at row_y + SHAPE_ROW_OFFSETS[shape] * row_spacing.
                       If a letter is also pending, draw the shape-offset line at that
                       letter's row. If no letter is pending, draw an offset line for
                       every row so the user can preview the sub-row position.
    """
    guide_color = apply_alpha("00ffffcc", "clock_letters")
    # Slightly dimmer guide for the shape preview so it doesn't overpower the letter guide.
    shape_guide_color = apply_alpha("00ffff88", "clock_letters")
    thickness = 2

    if pending_letter:
        for ltr in pending_letter:
            ltr_lower = ltr.lower()
            if ltr_lower in letters:
                idx = letters.index(ltr_lower)
                y = row_positions[idx]
                draw_line(canvas, (left, y), (right, y), guide_color, thickness)

    if pending_color:
        x_positions = [
            col_positions[colors.index(c.lower())]
            for c in pending_color if c.lower() in colors
        ]
        if len(x_positions) > 1:
            # Multiple colors pending: draw a single averaged midpoint line
            avg_x = sum(x_positions) / len(x_positions)
            draw_line(canvas, (avg_x, top), (avg_x, bottom), guide_color, thickness)
        elif len(x_positions) == 1:
            draw_line(canvas, (x_positions[0], top), (x_positions[0], bottom), guide_color, thickness)

    # Shape guide: row_y + SHAPE_ROW_OFFSETS[shape] * row_spacing
    if pending_shape and pending_shape in SHAPE_ROW_OFFSETS and letters:
        offset_fraction = SHAPE_ROW_OFFSETS[pending_shape]
        # Derive row_spacing from the actual row_positions (which already apply
        # margin_y) so the preview line lands exactly where the resolved move will
        # land. Matches the formula used in targeting.get_clock_letters_target.
        if len(row_positions) > 1:
            row_spacing = row_positions[1] - row_positions[0]
        else:
            row_spacing = (bottom - top) / 2
        offset_px = offset_fraction * row_spacing

        # If a specific letter is pending, anchor the shape guide to that row.
        # Otherwise, show the shape offset for every row as a preview band.
        anchor_indices: List[int] = []
        if pending_letter:
            for ltr in pending_letter:
                ltr_lower = ltr.lower()
                if ltr_lower in letters:
                    anchor_indices.append(letters.index(ltr_lower))
        if not anchor_indices:
            anchor_indices = list(range(len(row_positions)))

        for idx in anchor_indices:
            if idx < len(row_positions):
                y = row_positions[idx] + offset_px
                draw_line(canvas, (left, y), (right, y), shape_guide_color, thickness)
