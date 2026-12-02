"""Game-mode canvas drawing for the circle info panel.

Owns every paint call that is specific to game mode (concentric rings of hat
shapes with highlight + target indicator). Shared helpers (background, prompt
text, done screen, answer feedback) live in ``circle_info_draw`` and are
accessed via the ``draw`` alias to avoid duplicating logic.

Reads from ``circle_info_state``; writes ``state._shape_positions`` as part of
the game layout pass so callers can later resolve a position by name.
"""

import math

from talon import ctrl
from talon.skia import Path

from . import circle_info_state as state
from . import circle_info_draw as draw


def _compute_game_geometry(bg_radius, num_paths):
    """Return (sc, shape_h, ring_gap, first_dist) for game-mode ring layout."""
    remaining = num_paths
    r = 1
    num_rings = 0
    while remaining > 0:
        remaining -= min(r, remaining)
        num_rings += 1
        r += 1
    base_outer_edge = (state._BASE_FIRST_DIST
                       + (num_rings - 1) * state._BASE_RING_GAP
                       + state._BASE_SHAPE_H / 2)
    scale_factor = bg_radius / (base_outer_edge + 2)
    sc = state._BASE_SC * scale_factor * 0.70
    return (sc,
            state._BASE_SVG_H * sc,
            state._BASE_RING_GAP * scale_factor,
            state._BASE_FIRST_DIST * scale_factor)


def _draw_game_center(c, center_x, center_y, center_r, colors):
    """Center circle with feedback-tinted stroke + optional prompt text."""
    c.paint.style = c.paint.Style.STROKE
    if state._show_error:
        c.paint.stroke_width = 3
        c.paint.color = "ff0000ff"
    elif state._show_correct:
        c.paint.stroke_width = 3
        c.paint.color = "00ff00ff"
    else:
        c.paint.stroke_width = 2
        c.paint.color = "ffffffcc"
    c.draw_circle(center_x, center_y, center_r)

    if state._current_target and state._show_prompt:
        color_name, shape_name = state._current_target
        color_hex = dict(colors).get(color_name, "ffffff")
        c.paint.textsize = 24
        draw._draw_prompt_text(c, center_x, center_y - 6, color_name, shape_name, color_hex)


def _resolve_highlight(name, shape_name, hl_color, hl_shape):
    """Return True if this (color, shape) cell should be highlighted."""
    if state._current_target and (name, shape_name) == state._current_target:
        return True
    if hl_color is None and hl_shape is None:
        return False
    color_match = (hl_color is not None and name == hl_color)
    shape_match = (hl_shape is not None and shape_name == hl_shape)
    if hl_color is not None and hl_shape is not None:
        return color_match and shape_match
    return color_match or shape_match


def _draw_game_shape(c, sx, sy, sc, shape_h, hex_val, color_name, shape_name,
                    d, fill_rule, highlighted):
    """Paint one hat shape at (sx, sy) at the given scale."""
    shape_path = Path.from_svg(d)
    if fill_rule == "evenodd":
        shape_path.fill_type = Path.FillType.EVENODD
    alpha = "ff" if highlighted else "40"

    c.save()
    c.translate(sx - (state._BASE_SVG_W * sc) / 2, sy - shape_h / 2)
    c.scale(sc, sc)
    c.paint.style = c.paint.Style.FILL
    c.paint.color = f"{hex_val}{alpha}"
    c.draw_path(shape_path)
    c.paint.style = c.paint.Style.STROKE
    c.paint.stroke_width = 0.2
    stroke_base = "ffffff" if color_name in ("black",) else "000000"
    c.paint.color = f"{stroke_base}{alpha}"
    c.draw_path(shape_path)
    c.restore()

    # Target indicator circle (only on the prompted color+shape cell)
    if state._current_target and (color_name, shape_name) == state._current_target:
        indicator_r = max(shape_h, state._BASE_SVG_W * sc) * 0.8
        c.paint.style = c.paint.Style.STROKE
        c.paint.stroke_width = 2
        c.paint.color = "ffffffcc"
        c.draw_circle(sx, sy, indicator_r)


def _draw_game(c, center_x, center_y, bg_radius, colors, svg_paths):
    """Game mode: concentric rings with highlighting."""
    if state._done:
        draw._draw_done_screen(c, center_x, center_y)
        return

    state._shape_positions.clear()
    num_colors = len(colors)
    sweep = 360.0 / num_colors
    sc, shape_h, ring_gap, first_dist = _compute_game_geometry(bg_radius, len(svg_paths))

    mx, my = ctrl.mouse_pos()
    center_r = (first_dist - shape_h * 0.8) * 0.9
    _draw_game_center(c, center_x, center_y, center_r, colors)

    hl_color, hl_shape = state._highlight
    shape_idx = 0
    ring_num = 1
    dist = first_dist

    while shape_idx < len(svg_paths):
        shapes_this_ring = min(ring_num, len(svg_paths) - shape_idx)
        for i, (name, hex_val) in enumerate(colors):
            start_deg = i * sweep
            for k in range(shapes_this_ring):
                angle_deg = start_deg + (k + 0.5) * sweep / shapes_this_ring
                angle_rad = math.radians(angle_deg)
                sx = center_x + dist * math.cos(angle_rad)
                sy = center_y + dist * math.sin(angle_rad)
                shape_name, d, fill_rule = svg_paths[shape_idx + k]
                state._shape_positions[(name, shape_name)] = (sx - mx, sy - my)
                highlighted = _resolve_highlight(name, shape_name, hl_color, hl_shape)
                _draw_game_shape(c, sx, sy, sc, shape_h, hex_val, name, shape_name,
                                 d, fill_rule, highlighted)
        shape_idx += shapes_this_ring
        ring_num += 1
        dist += ring_gap

    # Progress counter at bottom of background circle
    c.paint.style = c.paint.Style.FILL
    c.paint.textsize = 16
    c.paint.color = "ffffff88"
    progress = f"{state._streak}/{state._GAME_STREAK_TARGET}"
    pw, _ = c.paint.measure_text(progress)
    c.draw_text(progress, center_x - pw / 2, center_y + bg_radius - 20)

    draw._draw_answer_feedback(c, center_x, center_y - bg_radius * 0.7)
