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
_MARGIN = 60  # keep hats clear of screen edges / labels
_shape_positions = {}  # {(color_name, shape_spoken_name): (x, y)} absolute screen coords


def _on_draw(c):
    svg_paths = load_svg_paths()
    if not svg_paths:
        c.paint.color = "ff0000"
        c.paint.textsize = 24
        c.draw_text("No SVGs found", 100, 100)
        return

    from .core.geometry.grid import grid_points
    from .rendering.colors import COLOR_REGISTRY, DISPLAY_COLORS
    colors = [(name, COLOR_REGISTRY[name][:6]) for name in DISPLAY_COLORS]
    _shape_positions.clear()

    # One hat per (color, shape), evenly spread over the whole screen:
    # shapes are columns, colors are rows.
    scale = 1.5
    svg_w = 12
    svg_h = 9
    rect = ui.main_screen().rect
    points = grid_points(
        len(svg_paths), len(colors), rect.x, rect.y, rect.width, rect.height,
        margin=_MARGIN,
    )

    for row_i, (color_name, color_hex) in enumerate(colors):
        for col_i, (name, d, fill_rule) in enumerate(svg_paths):
            px, py = points[row_i][col_i]
            _shape_positions[(color_name, name)] = (px, py)
            path = Path.from_svg(d)
            if fill_rule == "evenodd":
                path.fill_type = Path.FillType.EVENODD
            c.save()
            c.translate(px - svg_w * scale / 2, py - svg_h * scale / 2)
            c.scale(scale, scale)
            c.paint.color = color_hex
            c.paint.style = c.paint.Style.FILL
            c.draw_path(path)
            c.paint.color = "ffffff" if color_name in ("black", "center") else "000000"
            c.paint.style = c.paint.Style.STROKE
            c.paint.stroke_width = 0.4
            c.draw_path(path)
            c.restore()

    # Shape names along the top edge, color names down the left edge
    c.paint.textsize = 13
    c.paint.style = c.paint.Style.FILL
    for col_i, (name, _d, _fr) in enumerate(svg_paths):
        _label(c, name, points[0][col_i][0], rect.y + 4, "00ddff", center=True)
    for row_i, (color_name, color_hex) in enumerate(colors):
        _label(c, color_name, rect.x + 4, points[row_i][0][1] - 20, color_hex)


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


def _select(color: str, shape: str):
    """Move mouse to a color+shape position on the info panel."""
    pos = _shape_positions.get((color, shape))
    if not pos:
        return False
    ctrl.mouse_move(pos[0], pos[1])
    if _canvas:
        _canvas.freeze()
    return True


@mod.action_class
class Actions:
    def hats_info_show():
        """Show the hats info panel"""
        _show()

    def hats_info_hide():
        """Hide the hats info panel"""
        _hide()
