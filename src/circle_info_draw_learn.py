"""Learn-mode canvas drawing for the circle info panel.

Owns every paint call that is specific to learn mode (colors / shapes / combos /
quiz phases). Shared helpers (background, prompt text, done screen, answer
feedback, spoken color lookup) live in ``circle_info_draw`` and are accessed
via the ``draw`` alias to avoid duplicating logic.

Reads from ``circle_info_state``; never mutates phase / queue / streak state.
"""

from talon.skia import Path

from .rendering.svg_loader import load_svg_paths

from . import circle_info_state as state
from . import circle_info_draw as draw


def _draw_feedback_ring(c, cx, cy, radius):
    """Red/green ring overlay driven by show_error / show_correct."""
    if state._show_error:
        color = "ff0000ff"
    elif state._show_correct:
        color = "00ff00ff"
    else:
        return
    c.paint.style = c.paint.Style.STROKE
    c.paint.stroke_width = 3
    c.paint.color = color
    c.draw_circle(cx, cy, radius)


def _draw_learn_progress(c, center_x, text_y):
    """Phase/quiz progress counter shown beneath the learn-mode content."""
    c.paint.style = c.paint.Style.FILL
    c.paint.textsize = 16
    c.paint.color = "ffffff88"
    if state._phase == "quiz":
        progress = f"{state._streak}/{state._LEARN_STREAK_TARGET}"
    else:
        from .rendering.colors import DISPLAY_COLORS
        total = {"colors": len(DISPLAY_COLORS),
                 "shapes": len(load_svg_paths(default_first=True)),
                 "combos": state._LEARN_COMBO_COUNT}.get(state._phase, 0)
        done = max(0, total - len(state._learn_queue))
        progress = f"{state._phase.capitalize()} {done}/{total}"
    pw, _ = c.paint.measure_text(progress)
    c.draw_text(progress, center_x - pw / 2, text_y + 80)


def _draw_learn_colors_phase(c, center_x, center_y, bg_radius, color_name, color_hex):
    """Learn mode colors phase: huge color name + center feedback ring."""
    display_color = draw._get_spoken_color(color_name)
    c.paint.style = c.paint.Style.FILL
    c.paint.textsize = 72
    cw, _ = c.paint.measure_text(display_color)
    c.paint.style = c.paint.Style.STROKE
    c.paint.stroke_width = 4
    c.paint.color = "000000" if color_name not in ("black", "center") else "ffffff"
    c.draw_text(display_color, center_x - cw / 2, center_y + 20)
    c.paint.style = c.paint.Style.FILL
    c.paint.color = color_hex
    c.draw_text(display_color, center_x - cw / 2, center_y + 20)
    _draw_feedback_ring(c, center_x, center_y, bg_radius * 0.3)


def _draw_learn_shape_phase(c, center_x, center_y, bg_radius, color_name,
                            shape_name, color_hex, svg_paths):
    """Shapes / combos / quiz phases: big centered shape + prompt text.

    Returns ``text_y`` (the y at which prompt/progress text was drawn) or
    ``None`` if the target shape's SVG path was not found.
    """
    d = None
    fill_rule = "nonzero"
    for sname, sdata, srule in svg_paths:
        if sname == shape_name:
            d = sdata
            fill_rule = srule
            break
    if not d:
        return None

    learn_sc = (bg_radius * 0.4) / state._BASE_SVG_H
    shape_w = state._BASE_SVG_W * learn_sc
    shape_h = state._BASE_SVG_H * learn_sc
    shape_x = center_x - shape_w / 2
    shape_y = center_y - shape_h / 2 - 30  # shift up to make room for text

    shape_path = Path.from_svg(d)
    if fill_rule == "evenodd":
        shape_path.fill_type = Path.FillType.EVENODD

    c.save()
    c.translate(shape_x, shape_y)
    c.scale(learn_sc, learn_sc)
    c.paint.style = c.paint.Style.FILL
    c.paint.color = "ffffffff" if state._phase == "shapes" else color_hex
    c.draw_path(shape_path)
    c.paint.style = c.paint.Style.STROKE
    c.paint.stroke_width = 0.2
    c.paint.color = "ffffff" if color_name in ("black",) else "000000"
    c.draw_path(shape_path)
    c.restore()

    _draw_feedback_ring(c, center_x, center_y - 30, max(shape_w, shape_h) * 0.7)

    text_y = center_y + shape_h / 2 + 10
    c.paint.textsize = 36
    if state._show_prompt:
        show_c = state._phase not in ("colors", "shapes")
        show_s = state._phase != "colors"
        draw._draw_prompt_text(c, center_x, text_y, color_name, shape_name, color_hex,
                               show_color=show_c, show_shape=show_s)
    return text_y


def _draw_learn(c, center_x, center_y, bg_radius, colors, svg_paths):
    """Learn mode: one large shape centered with text below."""
    if state._done:
        draw._draw_done_screen(c, center_x, center_y)
        return
    if not state._current_target:
        return

    color_name, shape_name = state._current_target
    color_hex = dict(colors).get(color_name, "ffffff")

    if state._phase == "colors":
        _draw_learn_colors_phase(c, center_x, center_y, bg_radius, color_name, color_hex)
        text_y = center_y + 20
    else:
        text_y = _draw_learn_shape_phase(c, center_x, center_y, bg_radius,
                                         color_name, shape_name, color_hex, svg_paths)
        if text_y is None:
            return

    _draw_learn_progress(c, center_x, text_y)
    draw._draw_answer_feedback(c, center_x, center_y - bg_radius * 0.7)
