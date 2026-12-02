"""
Dense grid overlay rendering.

Draws a small, dense rectangle of colored letters centered on the mouse:
  Columns = letters, Rows = colors, ~10px spacing.
"""

import math
import time
from typing import Optional

from ...rendering.colors import get_color
from ...rendering.drawing import draw_text, draw_rect
from .config import get_dense_grid_colors, get_dense_grid_letters, get_dense_grid_spacing_x, get_dense_grid_spacing_y, get_dense_grid_row_types
from ...rendering.drawing import draw_line
from ..shared.alpha import apply_alpha, set_alpha
from ..shared.colors import is_dark_color
from ...rendering.wave import WaveState, compute_element_alpha, compute_element_alpha_cascade
from ...core.config import get_dense_grid_fade_style, get_setting
FONT_SIZE = 11
PADDING = 6
LIGHT_BG_COLOR = "ffffffaa"

TICKER_MIN = 0.2   # minimum opacity in the stepped distribution (20%)
TICKER_TICK_HZ = 10

def _ticker_row_alpha(row_index: int, num_rows: int) -> float:
    """Return a stepped opacity for this row based on a rotating 10Hz tick.

    Evenly distributes opacity from 1.0 (100%) down to TICKER_MIN across all
    rows. The assignment rotates by one row each 100ms tick, so the bright
    spot scrolls continuously through the grid.
    """
    if num_rows <= 1:
        return 1.0
    tick = int(time.time() * TICKER_TICK_HZ)
    level_index = (row_index - tick) % num_rows
    # level 0 = 1.0, level N-1 = TICKER_MIN
    return 1.0 - level_index * (1.0 - TICKER_MIN) / (num_rows - 1)


def draw_dense_grid_overlay(
    canvas,
    center_x: float,
    center_y: float,
    alpha: int = 255,
    wave_state: Optional[WaveState] = None,
):
    """
    Draw a small dense grid centered on (center_x, center_y).

    Args:
        canvas: Talon canvas object
        center_x: X center of the grid (mouse position)
        center_y: Y center of the grid (mouse position)
        alpha: Overall transparency (0-255) for fade effects
        wave_state: Optional wave animation state for per-element alpha
    """
    set_alpha("dense_grid", alpha)

    colors = get_dense_grid_colors()
    letters = get_dense_grid_letters()

    if not colors or not letters:
        return

    num_cols = len(letters)
    num_rows = len(colors)

    spacing_x = get_dense_grid_spacing_x()
    spacing_y = get_dense_grid_spacing_y()

    # Total grid size
    grid_width = (num_cols - 1) * spacing_x
    grid_height = (num_rows - 1) * spacing_y

    # Top-left of grid, centered on mouse
    grid_left = center_x - grid_width / 2
    grid_top = center_y - grid_height / 2

    # Optional grid-bounds background. Off by default — per-letter cell
    # opacity already provides contrast. Toggle via setting
    # "dense_grid_background_enabled" (see core/config.py).
    if get_setting("dense_grid_background_enabled", False):
        bg_rect = (
            grid_left - PADDING,
            grid_top - PADDING,
            grid_width + PADDING * 2,
            grid_height + PADDING * 2
        )
        draw_rect(canvas, bg_rect, apply_alpha("000000cc", "dense_grid"), thickness=0, filled=True)

    # Resolve fade style once per frame. "cascade" uses a vertical scrolling
    # band sampled by Y only; "ticker" uses a 10Hz per-row stepped opacity
    # that rotates one row per tick (no wave_state needed); "wave" / "uniform"
    # fall through to the radial sampler (which short-circuits to base_alpha
    # when wave_state is None).
    fade_style = get_dense_grid_fade_style()
    use_cascade = fade_style == "cascade" and wave_state is not None
    use_ticker = fade_style == "ticker"
    use_box_contained = fade_style == "box_contained"

    # box_contained: top and bottom rows stay fully visible; interior rows
    # fade with the base `alpha`, except the leftmost/rightmost 2% of each
    # interior line row and the col_idx==0 / col_idx==num_cols-1 ticks,
    # which act as permanent edge markers.
    EDGE_FRACTION = 0.02
    edge_w = grid_width * EDGE_FRACTION

    # Precompute max distance for radial wave (unused when cascade is active)
    max_dist = math.hypot(grid_width, grid_height) if wave_state else 0.0

    # Total cascade band height includes the background padding so elements
    # at the top/bottom of the visible bg track the band consistently.
    cascade_top = grid_top - PADDING
    cascade_height = grid_height + PADDING * 2
    if cascade_height <= 0:
        # Degenerate (single row or worse) — fall back to radial/uniform so we
        # don't divide by zero inside wave_alpha_cascade.
        use_cascade = False

    def _elem_alpha(x: float, y: float) -> int:
        """Per-element alpha for the active fade style."""
        if use_cascade:
            return compute_element_alpha_cascade(alpha, y, wave_state, cascade_top, cascade_height)
        return compute_element_alpha(alpha, x, y, wave_state, max_dist)

    row_types = get_dense_grid_row_types(num_rows)

    # Draw each color row
    for row_idx, color_name in enumerate(colors):
        y = grid_top + row_idx * spacing_y
        raw_color = get_color(color_name)
        row_type = row_types[row_idx] if row_idx < len(row_types) else "letters"

        # Ticker style: every element in this row shares one alpha derived
        # from the 10Hz row tick * base alpha. Computed once per row.
        if use_ticker:
            row_factor = _ticker_row_alpha(row_idx, num_rows)
            ticker_row_alpha = max(0, min(255, int(round(row_factor * alpha))))

        # box_contained: border rows (top/bottom letter rows) are pinned to
        # 255; interior line rows fade with the base `alpha` (with permanent
        # edge accents on line rows handled below). Use row_type rather than
        # index — both letter rows ARE the border by definition.
        is_border_row = use_box_contained and row_type == "letters"
        if use_box_contained:
            row_alpha_val = 255 if is_border_row else alpha

        def _row_alpha(x: float) -> int:
            """Alpha for an element at (x, y) on this row.

            Ticker bypasses _elem_alpha — every element in the row shares
            the row's precomputed alpha. box_contained returns the row's
            base value (255 for border rows, `alpha` for interior); per-edge
            and per-tick overrides live at the call sites that need them.
            Other styles fall through.
            """
            if use_ticker:
                return ticker_row_alpha
            if use_box_contained:
                return row_alpha_val
            return _elem_alpha(x, y)

        if row_type == "line":
            if use_box_contained and not is_border_row:
                # Interior line row: left/right 2% pinned at 255, middle 96%
                # fades with the base `alpha`. Same applies to the per-column
                # tick marks (col 0 and col N-1 pinned at 255).
                edge_color = apply_alpha(raw_color, alpha=255)
                fade_color = apply_alpha(raw_color, alpha=alpha)
                # Left edge segment
                draw_line(canvas, (grid_left, y), (grid_left + edge_w, y), edge_color, thickness=2)
                # Middle (fading) segment
                draw_line(
                    canvas,
                    (grid_left + edge_w, y),
                    (grid_left + grid_width - edge_w, y),
                    fade_color,
                    thickness=2,
                )
                # Right edge segment
                draw_line(
                    canvas,
                    (grid_left + grid_width - edge_w, y),
                    (grid_left + grid_width, y),
                    edge_color,
                    thickness=2,
                )
                # Vertical ticks: leftmost / rightmost columns pinned at 255,
                # all others fade with `alpha`.
                last_col = num_cols - 1
                for col_idx in range(num_cols):
                    x = grid_left + col_idx * spacing_x
                    tick_color = edge_color if (col_idx == 0 or col_idx == last_col) else fade_color
                    draw_line(canvas, (x, y - 4), (x, y + 4), tick_color, thickness=1)
                continue

            # Default line-row path (uniform / wave / cascade / ticker, or
            # box_contained border row → single solid alpha across the row).
            line_color = apply_alpha(raw_color, alpha=_row_alpha(center_x))
            draw_line(canvas, (grid_left, y), (grid_left + grid_width, y), line_color, thickness=2)
            # Vertical tick at each letter column so crossings are visually clear
            for col_idx in range(num_cols):
                x = grid_left + col_idx * spacing_x
                draw_line(canvas, (x, y - 4), (x, y + 4), line_color, thickness=1)
            continue

        needs_bg = is_dark_color(raw_color)
        # Reset paint state before drawing text. Prior line rows may have left
        # paint.style = STROKE and paint.stroke_width = 2, which would cause
        # draw_text to render with thicker, stroked glyphs (e.g. teal after
        # white). Cheap to do once per row; guarantees clean text rendering.
        canvas.paint.style = canvas.paint.Style.FILL
        canvas.paint.stroke_width = 0
        for col_idx, letter in enumerate(letters):
            x = grid_left + col_idx * spacing_x
            elem_alpha = _row_alpha(x)
            text_color = apply_alpha(raw_color, alpha=elem_alpha)

            if needs_bg:
                box_size = FONT_SIZE + 2
                draw_rect(
                    canvas,
                    (x - box_size / 2, y - box_size / 2, box_size, box_size),
                    apply_alpha(LIGHT_BG_COLOR, alpha=elem_alpha),
                    thickness=0,
                    filled=True
                )

            draw_text(
                canvas,
                (x, y),
                letter.upper(),
                text_color,
                font_size=FONT_SIZE,
                anchor="center"
            )
