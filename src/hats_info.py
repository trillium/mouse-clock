"""Hats info panel - renders cursorless hat SVGs with mouse clock colors."""

from talon import Context, Module, ui, ctrl, cron
from talon.canvas import Canvas
from talon.skia import Path, RoundRect
from talon.ui import Rect

from .rendering.svg_loader import load_svg_paths

mod = Module()
_ctx_tags = Context()

_canvas = None
_poll_job = None


def _on_draw(c):
    svg_paths = load_svg_paths()
    if not svg_paths:
        c.paint.color = "ff0000"
        c.paint.textsize = 24
        c.draw_text("No SVGs found", 100, 100)
        return

    from .rendering.colors import COLOR_REGISTRY
    fill = COLOR_REGISTRY["teal"][:6]
    shapes = {name: (d, fill_rule) for name, d, fill_rule in svg_paths}

    # One hat per target shape, at its cell center on a 5x2 screen grid.
    scale = 4
    svg_w = 12
    svg_h = 9
    rect = ui.main_screen().rect
    mouse = ctrl.mouse_pos()
    positions = hat_target_positions((rect.x, rect.y, rect.width, rect.height), mouse)

    # Clear zone around the cursor
    c.paint.style = c.paint.Style.STROKE
    c.paint.stroke_width = 2
    c.paint.color = "00ddff88"
    c.draw_circle(mouse[0], mouse[1], CLEAR_RADIUS)

    c.paint.textsize = 16
    for name, (px, py) in positions.items():
        if name not in shapes:
            continue
        d, fill_rule = shapes[name]
        path = Path.from_svg(d)
        if fill_rule == "evenodd":
            path.fill_type = Path.FillType.EVENODD
        c.save()
        c.translate(px - svg_w * scale / 2, py - svg_h * scale / 2)
        c.scale(scale, scale)
        c.paint.color = fill
        c.paint.style = c.paint.Style.FILL
        c.draw_path(path)
        c.paint.color = "000000"
        c.paint.style = c.paint.Style.STROKE
        c.paint.stroke_width = 0.4
        c.draw_path(path)
        c.restore()
        c.paint.style = c.paint.Style.FILL
        _label(c, name, px, py + svg_h * scale / 2 + 8, "00ddff", center=True)


def _label(c, text, x, y, color, center=False):
    text_w, _ = c.paint.measure_text(text)
    if center:
        x -= text_w / 2
    bg = "ddddddcc" if color in ("000000", "black") else "222222cc"
    c.paint.color = bg
    c.draw_rrect(RoundRect.from_rect(Rect(x - 2, y - 1, text_w + 4, 16), x=3, y=3))
    c.paint.color = color
    c.draw_text(text, x, y + 11)


def _poll_mouse():
    if _canvas:
        _canvas.freeze()


def _show():
    global _canvas, _poll_job
    _hide()
    screen = ui.main_screen()
    _canvas = Canvas.from_screen(screen)
    _canvas.register("draw", _on_draw)
    _canvas.freeze()
    _poll_job = cron.interval("16ms", _poll_mouse)
    _ctx_tags.tags = ["user.clock_ring_showing"]


def _hide():
    global _canvas, _poll_job
    _ctx_tags.tags = []
    if _poll_job:
        cron.cancel(_poll_job)
        _poll_job = None
    if _canvas:
        try:
            _canvas.unregister("draw", _on_draw)
        except Exception:
            pass
        _canvas.close()
        _canvas = None


def _select_shapes(shapes):
    """Move mouse to the average of the given shapes' current targets.

    One shape goes to its point; two or three go to their average. The position
    is computed from the live mouse position and screen, so it matches what the
    panel last drew and the panel need not be drawn.
    """
    rect = ui.main_screen().rect
    pos = hat_targets_average(
        (rect.x, rect.y, rect.width, rect.height), ctrl.mouse_pos(), list(shapes)
    )
    if not pos:
        return False
    ctrl.mouse_move(pos[0], pos[1])
    if _canvas:
        _canvas.freeze()
    return True


def _select(color: str, shape: str):
    """Move mouse to a shape's current target around the cursor (color ignored)."""
    return _select_shapes([shape])


@mod.action_class
class Actions:
    def hats_info_show():
        """Show the hats info panel"""
        _show()

    def hats_info_hide():
        """Hide the hats info panel"""
        _hide()

    def hats_move_to_shapes(shapes: list):
        """Move the mouse to the average of one to three hat shapes' current spots"""
        _select_shapes(shapes[:3])
