"""Canvas drawing for the circle info panel.

Slim dispatcher + shared helpers. Owns the ``_on_draw`` entry point that the
coordinator wires into the Talon canvas as the single draw callback, plus the
helpers shared by both learn and game modes:

- ``_get_spoken_color`` — shortest spoken form for a color name
- ``_draw_background`` — solid dark circular background
- ``_draw_prompt_text`` — color + shape name text
- ``_draw_answer_feedback`` — last-spoken-answer feedback line
- ``_draw_done_screen`` — done screen shared by both modes

Mode-specific drawing lives in sibling modules:

- :mod:`circle_info_draw_learn` — ``_draw_learn`` and learn-only helpers
- :mod:`circle_info_draw_game` — ``_draw_game`` and game-only helpers

Reads from ``circle_info_state``; never mutates phase / queue / streak state.
"""

from talon import registry, ui

from . import circle_info_state as state


def _get_spoken_color(color_name):
    """Find shortest spoken form for a color from the talon registry."""
    color_list = (registry.lists.get("user.color") or [{}])[0]
    spoken_forms = [k for k, v in color_list.items() if v == color_name]
    return min(spoken_forms, key=len) if spoken_forms else color_name


def _draw_background(c, center_x, center_y, bg_radius):
    """Solid dark circular background shared by both modes."""
    c.paint.style = c.paint.Style.FILL
    c.paint.color = "000000e8"
    c.draw_circle(center_x, center_y, bg_radius)


def _draw_prompt_text(c, center_x, center_y, color_name, shape_name, color_hex,
                      show_color=True, show_shape=True):
    """Draw color + shape name text at a position."""
    display_color = _get_spoken_color(color_name)
    c.paint.style = c.paint.Style.FILL
    if show_color:
        cw, _ = c.paint.measure_text(display_color)
        c.paint.style = c.paint.Style.STROKE
        c.paint.stroke_width = 3
        c.paint.color = "000000" if color_name not in ("black", "center") else "ffffff"
        c.draw_text(display_color, center_x - cw / 2, center_y)
        c.paint.style = c.paint.Style.FILL
        c.paint.color = color_hex
        c.draw_text(display_color, center_x - cw / 2, center_y)
    if show_shape:
        offset = 36 if show_color else 0
        sw, _ = c.paint.measure_text(shape_name)
        c.paint.style = c.paint.Style.FILL
        c.paint.color = "ffffffcc"
        c.draw_text(shape_name, center_x - sw / 2, center_y + offset)


def _draw_answer_feedback(c, center_x, y):
    """Draw the last spoken answer as feedback text above the content area."""
    if not state._last_answer or state._last_answer_correct is None:
        return
    c.paint.style = c.paint.Style.FILL
    c.paint.textsize = 20
    c.paint.color = "00ff00cc" if state._last_answer_correct else "ff4444cc"
    tw, _ = c.paint.measure_text(state._last_answer)
    c.draw_text(state._last_answer, center_x - tw / 2, y)


def _draw_done_screen(c, center_x, center_y):
    """Shared done screen for both modes."""
    c.paint.style = c.paint.Style.FILL
    c.paint.textsize = 36
    c.paint.color = "00ff00ff"
    text = "Nice! Game time..." if state._mode == "learn" else "You win!"
    tw, _ = c.paint.measure_text(text)
    c.draw_text(text, center_x - tw / 2, center_y)
    if state._mode == "game":
        c.paint.textsize = 20
        c.paint.color = "ffffff66"
        hint = "say \"circle info hide\" to close"
        hw, _ = c.paint.measure_text(hint)
        c.draw_text(hint, center_x - hw / 2, center_y + 50)


def _on_draw(c):
    # Deferred imports break the import cycle: the learn/game sibling modules
    # import this module for shared helpers; importing them here (after this
    # module is fully loaded) avoids partial-init lookups at module load time.
    from .rendering.colors import COLOR_REGISTRY, DISPLAY_COLORS
    from .rendering.svg_loader import load_svg_paths
    from . import circle_info_draw_learn as _learn
    from . import circle_info_draw_game as _game

    colors = [(name, COLOR_REGISTRY[name][:6]) for name in DISPLAY_COLORS]
    if not colors:
        return

    svg_paths = load_svg_paths(default_first=True)
    if not svg_paths:
        return

    screen = ui.main_screen()
    screen_h = screen.rect.height
    center_x = screen.rect.x + screen.rect.width / 2
    center_y = screen.rect.y + screen_h / 2
    bg_radius = 0.475 * screen_h

    _draw_background(c, center_x, center_y, bg_radius)

    if state._mode == "learn":
        _learn._draw_learn(c, center_x, center_y, bg_radius, colors, svg_paths)
    else:
        _game._draw_game(c, center_x, center_y, bg_radius, colors, svg_paths)
