"""
Clock letters overlay rendering.

Draws letters in a grid: rows = letters, columns = colors.
Each letter appears once per color, horizontally distributed.
Columns can be "letters" (letter grid) or "line" (vertical colored line).
"""

import math
from typing import List, Optional, Tuple

from talon.skia import Paint

from ...rendering.colors import get_color
from ...rendering.drawing import draw_text, draw_rect, draw_line, draw_dot
from ...core.constants import SHAPE_ROW_OFFSETS
from .config import (
    get_text_color, get_text_bg_color,
    get_clock_letters_colors, get_clock_letters_letters, get_column_types,
    get_box_size, get_font_size, get_font_family,
)
from .font import _get_typeface
from .guide_lines import _draw_guide_lines
from .layout import calculate_row_positions, calculate_column_positions
from .shapes import draw_shape_icons
from ..shared.alpha import apply_alpha, set_alpha
from ..shared.colors import is_dark_color
from ...rendering.wave import WaveState, compute_element_alpha, compute_element_alpha_cascade
from ...core.config import get_clock_letters_fade_style, get_setting


# Light background for dark text colors
LIGHT_BG_COLOR = "ffffffaa"  # Semi-transparent white

# Line column width and row-crossing tick dimensions
LINE_COLUMN_WIDTH = 3
TICK_HALF_W = 6   # half-width of the tick mark across a line column (12px total)
TICK_THICKNESS = 1


def _draw_line_column(canvas, x, screen_top, screen_bottom, color, alpha):
    """Draw a vertical colored line spanning the full screen height.

    Args:
        canvas: Talon canvas object
        x: X position for the line
        screen_top: Top of screen
        screen_bottom: Bottom of screen
        color: Color name string
        alpha: Current alpha value (0-255)
    """
    raw_color = get_color(color)
    line_color = apply_alpha(raw_color, "clock_letters")
    draw_line(canvas, (x, screen_top), (x, screen_bottom), line_color, LINE_COLUMN_WIDTH)


def draw_clock_letters_overlay(
    canvas,
    screen_rect: Tuple[float, float, float, float],
    alpha: int = 255,
    pending_letter: Optional[List[str]] = None,
    pending_color: Optional[List[str]] = None,
    pending_shape: Optional[str] = None,
    wave_state: Optional[WaveState] = None,
):
    """
    Draw the clock letters overlay with pluggable column renderers.

    Columns with type "letters" draw the standard letter grid.
    Columns with type "line" draw a vertical colored line.

    Args:
        canvas: Talon canvas object
        screen_rect: (left, top, right, bottom) screen bounds
        alpha: Overall transparency (0-255) for fade effects
        pending_letter: Letters pending partial input — draws horizontal guide line at each row.
        pending_color: Colors pending partial input — draws vertical guide line at each column.
        pending_shape: Row shape modifier pending — draws horizontal guide line at sub-row offset.
        wave_state: Optional wave animation state for per-element alpha
    """
    set_alpha("clock_letters", alpha)

    left, top, right, bottom = screen_rect
    screen_width = right - left
    screen_height = bottom - top

    # Optional full-screen wash behind the letter grid. Off by default — the
    # per-letter [ A ] background boxes already provide contrast and the
    # rest of the screen stays usable. Toggle via setting
    # "clock_letters_full_screen_wash" (see core/config.py).
    if get_setting("clock_letters_full_screen_wash", False):
        draw_rect(canvas, (left, top, screen_width, screen_height), "000000aa", thickness=0, filled=True)

    colors = get_clock_letters_colors()
    letters = get_clock_letters_letters()

    if not colors or not letters:
        print("[clock_letters] WARNING: no colors or letters, returning early")
        return

    column_types = get_column_types()
    row_positions = calculate_row_positions(top, bottom, len(letters))
    col_positions = calculate_column_positions(left, right, len(colors))

    bg_color = apply_alpha(get_text_bg_color(), "clock_letters")
    box_size = get_box_size()
    font_size = get_font_size()

    # Apply monospace font. Set once before the draw loop — paint state persists
    # across draws within this canvas call, so we don't need to re-apply per cell.
    tf = _get_typeface()
    if tf is not None:
        canvas.paint.typeface = tf

    # Resolve the clock_letters-specific fade style. "uniform" force-nulls the
    # wave_state so existing radial code paths short-circuit to base_alpha
    # without needing per-call branches. "wave" keeps current radial behavior.
    # "cascade" swaps the sampler to vertical-scroll.
    fade_style = get_clock_letters_fade_style()
    if fade_style == "uniform":
        wave_state = None
    use_cascade = fade_style == "cascade" and wave_state is not None and screen_height > 0

    # Precompute max distance for radial wave (unused when cascade is active)
    max_dist = math.hypot(screen_width, screen_height) if wave_state else 0.0

    def _elem_alpha(x: float, y: float) -> int:
        """Per-element alpha sampler honoring the active fade style.

        Mirrors the dispatch in dense_grid so future fade styles only need
        wiring in one place per renderer.
        """
        if use_cascade:
            return compute_element_alpha_cascade(alpha, y, wave_state, top, screen_height)
        return compute_element_alpha(alpha, x, y, wave_state, max_dist)

    # First pass: draw "line" columns (full-height vertical lines)
    for col_idx, color_name in enumerate(colors):
        if col_idx < len(column_types) and column_types[col_idx] == "line":
            x = col_positions[col_idx]
            _draw_line_column(canvas, x, top, bottom, color_name, alpha)
            # Tick marks at each letter row so crossings are visually clear
            tick_color = apply_alpha(get_color(color_name), "clock_letters")
            for row_y in row_positions:
                draw_line(canvas, (x - TICK_HALF_W, row_y), (x + TICK_HALF_W, row_y), tick_color, TICK_THICKNESS)

    # Dash markers: horizontal line at col_x + gap/3 (right of each column except last)
    # Dot markers: filled circle at col_x - gap/3 (left of each column except first)
    DASH_HALF_W = 6
    DOT_RADIUS = 3
    dash_markers = []  # (x, color_name)
    dot_markers = []   # (x, color_name)
    for i, col_x in enumerate(col_positions):
        if i < len(col_positions) - 1:
            gap = col_positions[i + 1] - col_x
            dash_markers.append((col_x + gap / 3, colors[i]))
        if i > 0:
            gap = col_x - col_positions[i - 1]
            dot_markers.append((col_x - gap / 3, colors[i]))

    # Reset paint to a known clean state before the letter pass — the first pass
    # (line columns, ticks, dash/dot markers) leaves paint.style=STROKE and
    # stroke_width at various values which can affect text rendering.
    canvas.paint.style = Paint.Style.FILL
    canvas.paint.stroke_width = 2

    # Second pass: draw letters for "letters" columns, row by row
    for row_idx, letter in enumerate(letters):
        y = row_positions[row_idx]

        for col_idx, color_name in enumerate(colors):
            # Skip "line" columns — they were drawn in the first pass
            col_type = column_types[col_idx] if col_idx < len(column_types) else "letters"
            if col_type == "line":
                continue

            x = col_positions[col_idx]
            raw_color = get_color(color_name)

            # Per-element alpha: dispatched by active fade style (uniform / wave / cascade)
            elem_alpha = _elem_alpha(x, y)
            text_color = apply_alpha(raw_color, alpha=elem_alpha)

            # Use light background for dark text colors (like black)
            if is_dark_color(raw_color):
                box_bg = apply_alpha(LIGHT_BG_COLOR, alpha=elem_alpha)
            else:
                box_bg = apply_alpha(get_text_bg_color(), alpha=elem_alpha)

            # Draw background box centered at (x, y)
            box_left = x - box_size / 2
            box_top = y - box_size / 2
            draw_rect(
                canvas,
                (box_left, box_top, box_size, box_size),
                box_bg,
                thickness=0,
                filled=True
            )

            # Draw the letter (centered in box)
            draw_text(
                canvas,
                (x, y),
                letter.upper(),
                text_color,
                font_size=font_size,
                anchor="center"
            )

        # Draw dash markers (short horizontal lines, right of each column)
        for dash_x, dash_color_name in dash_markers:
            elem_alpha = _elem_alpha(dash_x, y)
            dash_color = apply_alpha(get_color(dash_color_name), alpha=elem_alpha)
            draw_line(canvas, (dash_x - DASH_HALF_W, y), (dash_x + DASH_HALF_W, y), dash_color, thickness=2)

        # Draw dot markers (filled circles, left of each column)
        for dot_x, dot_color_name in dot_markers:
            elem_alpha = _elem_alpha(dot_x, y)
            dot_color = apply_alpha(get_color(dot_color_name), alpha=elem_alpha)
            draw_dot(canvas, (dot_x, y), DOT_RADIUS, dot_color)

    # Shape icon pass: render Cursorless hat SVG icons at each (sub-row, color column)
    # position so the user can preview where "<color> <shape> <letter>" will land.
    # Pass _elem_alpha so cascade fade style applies to icons, not just letters.
    draw_shape_icons(
        canvas, colors, letters, column_types,
        col_positions, row_positions,
        _elem_alpha,
    )

    # Reset paint style after shape pass — canvas.restore() restores transform
    # only, not paint properties. Leave in a clean state for guide lines.
    canvas.paint.style = Paint.Style.FILL
    canvas.paint.stroke_width = 2

    # Draw guide lines for any pending partial input
    _draw_guide_lines(
        canvas, left, top, right, bottom,
        row_positions, col_positions,
        letters, colors,
        pending_letter, pending_color,
        pending_shape=pending_shape,
    )
