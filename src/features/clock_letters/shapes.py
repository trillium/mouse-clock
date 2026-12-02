"""
Shape icon rendering for the clock letters overlay.

Renders Cursorless hat SVG icons at each (sub-row, color column) position so
the user can preview where "<color> <shape> <letter>" will land. Only shapes
with a non-zero SHAPE_ROW_OFFSETS entry (the "ladder" shapes: wing/curve/bolt/
fox) are drawn — zero-offset shapes share the row center with the letter and
would just clutter the grid.
"""

from typing import Callable, List

from talon.skia import Paint, Path

from ...core.constants import SHAPE_ROW_OFFSETS
from ...rendering.colors import get_color
from ...rendering.svg_loader import load_svg_paths
from ..shared.alpha import apply_alpha


# Module-level cache of skia Path objects keyed by spoken shape name (e.g. "curve").
# Path.from_svg is non-trivial; we only want to call it once per shape across all
# frames. Populated lazily on first draw.
_shape_path_cache: dict = {}


def _get_shape_path_cache() -> dict:
    """Build (once) and return the {spoken_name: skia.Path} cache for hat shapes."""
    global _shape_path_cache
    if not _shape_path_cache:
        for name, d, fill_rule in load_svg_paths():
            p = Path.from_svg(d)
            if fill_rule == "evenodd":
                p.fill_type = Path.FillType.EVENODD
            _shape_path_cache[name] = p
    return _shape_path_cache


def draw_shape_icons(
    canvas,
    colors: List[str],
    letters: List[str],
    column_types: List[str],
    col_positions: List[float],
    row_positions: List[float],
    elem_alpha: Callable[[float, float], int],
):
    """Render Cursorless hat SVG icons at each (sub-row, color column) position.

    Mirrors the per-element alpha computation used by the letter pass so icon
    fade matches the surrounding grid. Caller is responsible for resetting paint
    state after this returns — canvas.restore() restores transform only.

    Args:
        canvas: Talon canvas object
        colors: Ordered list of color names per column
        letters: Ordered list of letters per row
        column_types: Per-column type ("letters" or "line"); "line" columns skipped
        col_positions: X position of each column center
        row_positions: Y position of each row center
        elem_alpha: Caller-supplied (x, y) -> int alpha sampler. The caller owns
                    fade-style dispatch (uniform / wave / cascade) so this module
                    doesn't need to know which sampler is active.
    """
    active_shapes = [
        (name, frac) for name, frac in SHAPE_ROW_OFFSETS.items() if frac != 0.0
    ]
    if not active_shapes:
        return

    SVG_W = 12
    SVG_H = 9
    SHAPE_SCALE = 0.75
    shape_paths = _get_shape_path_cache()
    # Derive row_spacing from actual row_positions (margin_y already applied)
    # so the icon centers align with the targeting offsets.
    if len(row_positions) > 1:
        actual_row_spacing = row_positions[1] - row_positions[0]
    else:
        # Fall back to half the span between first row and an implicit second row.
        # In practice draw_clock_letters_overlay never calls this with <2 rows,
        # but keep the guard so a future single-row config doesn't crash.
        actual_row_spacing = row_positions[0] if row_positions else 0.0

    for shape_name, offset_frac in active_shapes:
        shape_path = shape_paths.get(shape_name)
        if shape_path is None:
            # Shape declared in SHAPE_ROW_OFFSETS but no SVG asset for it — skip
            # rather than crash, so adding a new offset row is forgiving.
            continue

        for row_idx in range(len(letters)):
            row_y = row_positions[row_idx]
            shape_y = row_y + offset_frac * actual_row_spacing

            for col_idx, color_name in enumerate(colors):
                col_type = (
                    column_types[col_idx]
                    if col_idx < len(column_types)
                    else "letters"
                )
                if col_type == "line":
                    continue
                col_x = col_positions[col_idx]

                raw_color = get_color(color_name)
                a = elem_alpha(col_x, shape_y)
                fill_color = apply_alpha(raw_color, alpha=a)
                outline_color = apply_alpha("000000ff", alpha=a)

                draw_x = col_x - SVG_W * SHAPE_SCALE / 2
                draw_y = shape_y - SVG_H * SHAPE_SCALE / 2

                canvas.save()
                canvas.translate(draw_x, draw_y)
                canvas.scale(SHAPE_SCALE, SHAPE_SCALE)
                # Fill in column color
                canvas.paint.color = fill_color
                canvas.paint.style = Paint.Style.FILL
                canvas.draw_path(shape_path)
                # Thin black outline for readability over varied backgrounds
                canvas.paint.color = outline_color
                canvas.paint.style = Paint.Style.STROKE
                canvas.paint.stroke_width = 0.5
                canvas.draw_path(shape_path)
                canvas.restore()
