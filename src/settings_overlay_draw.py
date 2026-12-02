"""Drawing logic for the clock settings overlay.

Pure rendering — no Talon Module/Context. Only canvas/paint/Skia imports
and the trillium_talon overlay_kit drawing helpers (lazy-imported to avoid
load-order issues with the trillium → trillium_talon dependency).

Caller (settings_overlay.py) owns settings spec + default lookup and passes
them in. This module only paints.
"""

from talon import ui
from talon.skia.canvas import Canvas as SkiaCanvas
from talon.ui import Rect

from .core.config import (
    get_setting, get_active_colors, get_active_letters, get_active_styles,
)


def _get_overlay_kit():
    """Lazy import of overlay_kit to avoid load-order issues.

    overlay_kit lives in trillium_talon which loads AFTER this package
    (trillium < trillium_talon alphabetically). Deferring the import keeps
    module load on Talon restart safe.
    """
    from trillium.utils.overlay_kit import (
        draw_dim_backdrop, draw_panel_frame, draw_separator,
    )
    return draw_dim_backdrop, draw_panel_frame, draw_separator


# ── Style constants ──
DIM_BG, PANEL_BG, PANEL_BORDER = "000000cc", "1a2e2eee", "4a8a7a"
CORNER_RADIUS, PANEL_PAD = 16, 40
TEXT_COLOR, DIM_COLOR, ACCENT = "ffffffff", "aaaaaa", "5ab5a0"
HEADER_COLOR, LINE_COLOR, VALUE_COLOR = "ffffffff", "3a5a5a", "aa44ffff"
HEADER_SIZE, ROW_HEIGHT, FONT_SIZE = 28, 28, 15
NUM_SIZE, HINT_SIZE, LABEL_SIZE = 16, 13, 13
NUM_COL_W, LABEL_COL_W = 32, 180


def draw_overlay(c: SkiaCanvas, overlay, settings_spec, adjustable, get_default_fn):
    """Render the settings panel.

    Args:
        c: Skia canvas to paint on.
        overlay: DismissibleOverlay instance (for set_panel_rect / draw_close_hint).
        settings_spec: full SETTINGS_SPEC list (tuples + section-header strings).
        adjustable: flat list of adjustable tuples (used for row count only).
        get_default_fn: callable(key, spec_default) -> default value.
    """
    draw_dim_backdrop, draw_panel_frame, draw_separator = _get_overlay_kit()
    screen = ui.main_screen()
    sr = screen.rect
    draw_dim_backdrop(c, sr, DIM_BG)

    section_count = sum(1 for s in settings_spec if isinstance(s, str))
    row_count = len(adjustable)
    panel_w = sr.width * 0.40
    panel_h = (
        PANEL_PAD + HEADER_SIZE + 12 + ROW_HEIGHT
        + ROW_HEIGHT * row_count + ROW_HEIGHT * section_count + 16
        + ROW_HEIGHT * 3 + 12 + HINT_SIZE + PANEL_PAD
    )
    panel_x = sr.x + (sr.width - panel_w) / 2
    panel_y = sr.y + (sr.height - panel_h) / 2
    panel_rect = Rect(panel_x, panel_y, panel_w, panel_h)
    overlay.set_panel_rect(panel_rect)
    draw_panel_frame(c, panel_rect, CORNER_RADIUS, PANEL_BG, PANEL_BORDER)

    c.save()
    c.clip_rect(panel_rect)
    cx = panel_x + PANEL_PAD
    cy = panel_y + PANEL_PAD
    content_w = panel_w - PANEL_PAD * 2

    # Header
    c.paint.textsize = HEADER_SIZE
    c.paint.color = HEADER_COLOR
    c.draw_text("Clock Settings", cx, cy + HEADER_SIZE)
    overlay.draw_close_hint(c, panel_x, panel_y, panel_w, PANEL_PAD)
    cy += HEADER_SIZE + 12

    # Column headers
    c.paint.textsize = FONT_SIZE
    c.paint.color = DIM_COLOR
    c.draw_text("#", cx, cy + FONT_SIZE)
    c.draw_text("Setting", cx + NUM_COL_W, cy + FONT_SIZE)
    c.draw_text("Value", cx + NUM_COL_W + LABEL_COL_W, cy + FONT_SIZE)
    cy += ROW_HEIGHT
    draw_separator(c, cx, cx + content_w, cy - 6, LINE_COLOR)

    # Setting rows with section headers
    row_num = 0
    for entry in settings_spec:
        if isinstance(entry, str):
            # Section header
            cy += 6
            c.paint.textsize = LABEL_SIZE
            c.paint.color = ACCENT
            c.paint.font.embolden = True
            c.draw_text(f"── {entry} ──", cx, cy + LABEL_SIZE)
            c.paint.font.embolden = False
            cy += ROW_HEIGHT
            continue
        key, label, default, _inc, fmt_fn = entry
        row_num += 1
        current = get_setting(key, get_default_fn(key, default))
        # Row number
        c.paint.textsize = NUM_SIZE
        c.paint.color = ACCENT
        c.paint.font.embolden = True
        c.draw_text(str(row_num), cx, cy + FONT_SIZE)
        c.paint.font.embolden = False
        # Label
        c.paint.textsize = FONT_SIZE
        c.paint.color = TEXT_COLOR
        c.draw_text(label, cx + NUM_COL_W, cy + FONT_SIZE)
        # Value (highlighted if non-default)
        is_default = current == get_default_fn(key, default)
        c.paint.color = DIM_COLOR if is_default else VALUE_COLOR
        c.paint.font.embolden = not is_default
        c.draw_text(fmt_fn(current), cx + NUM_COL_W + LABEL_COL_W, cy + FONT_SIZE)
        c.paint.font.embolden = False
        cy += ROW_HEIGHT

    # Separator before list counts
    cy += 4
    draw_separator(c, cx, cx + content_w, cy, LINE_COLOR)
    cy += 12

    # Read-only list counts
    for name, count in [
        ("Active Colors", len(get_active_colors())),
        ("Active Letters", len(get_active_letters())),
        ("Active Styles", len(get_active_styles())),
    ]:
        c.paint.textsize = LABEL_SIZE
        c.paint.color = DIM_COLOR
        c.draw_text(f"{name}: {count}", cx, cy + LABEL_SIZE)
        cy += ROW_HEIGHT

    # Command hint
    cy += 4
    c.paint.textsize = HINT_SIZE
    c.paint.color = DIM_COLOR
    c.draw_text(
        '"increase/decrease/reset <n>"  ·  "clock settings close" or esc',
        cx, cy + HINT_SIZE,
    )
    c.restore()
