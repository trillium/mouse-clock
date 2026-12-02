"""
Point label rendering for saved interaction points.

Draws symbol pins as: circular background + SVG hat shape centered on it.
Color variants change the circle fill and shape color.
Numbered recent points render as simple text labels.
"""

from typing import List, Tuple

from talon.skia import Paint, Path

from ..colors import with_alpha
from ..svg_loader import load_svg_paths
from ...core.point_store import PIN_COLOR_HEX


# Visual constants — symbol pins
SYMBOL_RADIUS = 11
SVG_W = 12  # Native SVG viewBox width
SVG_H = 9   # Native SVG viewBox height
SYMBOL_SCALE = 1.5  # Scale factor for SVG inside circle
BG_ALPHA_RATIO = 0.6
STROKE_WIDTH = 0.4

# Visual constants — numbered labels (recent history)
LABEL_FONT_SIZE = 13
LABEL_OFFSET_Y = -12
LABEL_PAD_X = 4
LABEL_PAD_Y = 2
BG_CORNER_RADIUS = 3

# Cached SVG lookup: {spoken_name: (d, fill_rule)}
_svg_cache = None


def _get_svg_map() -> dict:
    """Build a lookup from spoken shape name to SVG path data."""
    global _svg_cache
    if _svg_cache is None:
        _svg_cache = {}
        for name, d, fill_rule in load_svg_paths():
            _svg_cache[name] = (d, fill_rule)
    return _svg_cache


def _draw_symbol_pin(canvas, paint, x, y, shape, color, alpha):
    """Draw a single symbol pin: dark circle + SVG shape."""
    svg_map = _get_svg_map()
    entry = svg_map.get(shape)
    if entry is None:
        return

    d, fill_rule = entry
    bg_alpha = int(alpha * BG_ALPHA_RATIO)

    # Pick colors based on variant
    color_hex = PIN_COLOR_HEX.get(color, PIN_COLOR_HEX["default"])
    is_dark = color in ("blue", "purple")

    # 1. Draw circular background
    paint.style = Paint.Style.FILL
    paint.color = with_alpha("000000ff", bg_alpha)
    canvas.draw_circle(x, y, SYMBOL_RADIUS)

    # 2. Draw colored border ring
    paint.style = Paint.Style.STROKE
    paint.stroke_width = 1.5
    paint.color = with_alpha(color_hex[:6] + "ff", alpha)
    canvas.draw_circle(x, y, SYMBOL_RADIUS)

    # 3. Draw SVG shape centered in circle
    path = Path.from_svg(d)
    if fill_rule == "evenodd":
        path.fill_type = Path.FillType.EVENODD

    sc = SYMBOL_SCALE
    # Center the scaled SVG inside the circle
    offset_x = x - (SVG_W * sc) / 2
    offset_y = y - (SVG_H * sc) / 2

    canvas.save()
    canvas.translate(offset_x, offset_y)
    canvas.scale(sc, sc)

    # Fill with the pin's color
    paint.style = Paint.Style.FILL
    paint.color = with_alpha(color_hex[:6] + "ff", alpha)
    canvas.draw_path(path)

    # Stroke for contrast
    paint.style = Paint.Style.STROKE
    paint.stroke_width = STROKE_WIDTH
    stroke_color = "ffffffff" if is_dark else "000000ff"
    paint.color = with_alpha(stroke_color, alpha)
    canvas.draw_path(path)

    canvas.restore()


def _draw_number_label(canvas, paint, x, y, label, alpha):
    """Draw a numbered recent-point label (text + dark background)."""
    bg_alpha = int(alpha * BG_ALPHA_RATIO)

    # Draw a small dot
    paint.style = Paint.Style.FILL
    paint.color = with_alpha("ffffffff", alpha)
    canvas.draw_circle(x, y, 3)

    # Measure text
    paint.textsize = LABEL_FONT_SIZE
    text_rect = paint.measure_text(label)[1]
    text_w = text_rect.width
    text_h = LABEL_FONT_SIZE

    # Background rect
    from talon import skia, ui
    bg_x = x - text_w / 2 - LABEL_PAD_X
    bg_y = y + LABEL_OFFSET_Y - text_h - LABEL_PAD_Y
    bg_w = text_w + LABEL_PAD_X * 2
    bg_h = text_h + LABEL_PAD_Y * 2

    paint.style = Paint.Style.FILL
    paint.color = with_alpha("000000ff", bg_alpha)
    bg_rect = ui.Rect(bg_x, bg_y, bg_w, bg_h)
    rrect = skia.RoundRect.from_rect(bg_rect, x=BG_CORNER_RADIUS, y=BG_CORNER_RADIUS)
    canvas.draw_rrect(rrect)

    # Draw label text
    paint.style = Paint.Style.FILL
    paint.color = with_alpha("ffffffff", alpha)
    paint.textsize = LABEL_FONT_SIZE
    canvas.draw_text(label, x - text_w / 2, y + LABEL_OFFSET_Y)


def draw_point_labels(
    canvas,
    points: List[Tuple[str, str, float, float]],
    alpha: int = 255,
):
    """Draw interaction points on the overlay.

    Args:
        canvas: Talon canvas object
        points: List of (shape_or_number, color_or_type, abs_x, abs_y)
                color_or_type is "number" for recent history, else a pin color
        alpha: Overall alpha (0-255) for fade support
    """
    if not points or alpha <= 0:
        return

    paint = canvas.paint

    for shape, color, x, y in points:
        if color == "number":
            _draw_number_label(canvas, paint, x, y, shape, alpha)
        else:
            _draw_symbol_pin(canvas, paint, x, y, shape, color, alpha)
