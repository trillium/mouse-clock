"""
Clock letters layout setting actions.

Voice-adjustable control of margins, box size, and font size.
Settings persist to settings.json and take effect immediately if the clock is active.
"""

from talon import Module
from ..core.config import get_setting, set_setting, reset_setting, flush_settings
from .instance import get_mouse_clock_instance

mod = Module()

_LAYOUT_KEYS = [
    "clock_letters_margin_x",
    "clock_letters_margin_y",
    "clock_letters_box_size",
    "clock_letters_font_size",
]


def _persist_and_refresh(key: str, value):
    set_setting(key, value, persist=True)
    mc = get_mouse_clock_instance()
    if mc.active:
        mc.refresh_canvases()


@mod.action_class
class LayoutActions:
    def mouse_clock_letters_set_margin(px: int):
        """Set clock letters edge margin (both x and y axes) in pixels."""
        set_setting("clock_letters_margin_x", px, persist=False)
        _persist_and_refresh("clock_letters_margin_y", px)
        print(f"clock_letters margin: {px}px")

    def mouse_clock_letters_set_margin_x(px: int):
        """Set clock letters horizontal edge margin in pixels."""
        _persist_and_refresh("clock_letters_margin_x", px)
        print(f"clock_letters margin_x: {px}px")

    def mouse_clock_letters_set_margin_y(px: int):
        """Set clock letters vertical edge margin in pixels."""
        _persist_and_refresh("clock_letters_margin_y", px)
        print(f"clock_letters margin_y: {px}px")

    def mouse_clock_letters_set_box_size(px: int):
        """Set clock letters letter box size in pixels."""
        _persist_and_refresh("clock_letters_box_size", px)
        print(f"clock_letters box_size: {px}px")

    def mouse_clock_letters_set_font_size(px: int):
        """Set clock letters font size in pixels."""
        _persist_and_refresh("clock_letters_font_size", px)
        print(f"clock_letters font_size: {px}px")

    def mouse_clock_letters_reset_layout():
        """Reset all clock letters layout settings to defaults."""
        for key in _LAYOUT_KEYS:
            reset_setting(key)
        flush_settings()
        mc = get_mouse_clock_instance()
        if mc.active:
            mc.refresh_canvases()
        print("clock_letters layout reset to defaults")

    def mouse_clock_letters_show_layout():
        """Print current clock letters layout settings."""
        mx = get_setting("clock_letters_margin_x", 24)
        my = get_setting("clock_letters_margin_y", 32)
        bs = get_setting("clock_letters_box_size", 24)
        fs = get_setting("clock_letters_font_size", 18)
        print(f"clock_letters layout → margin_x={mx}  margin_y={my}  box_size={bs}  font_size={fs}")

    def mouse_clock_letters_set_column_type(color: str, col_type: str):
        """Set a clock_letters color column to 'letters' or 'line'."""
        from ..features.clock_letters.config import get_clock_letters_colors, get_column_types
        colors = get_clock_letters_colors()
        if color not in colors:
            print(f"clock column: color '{color}' not in active colors")
            return
        types = list(get_column_types())
        while len(types) < len(colors):
            types.append("letters")
        types[colors.index(color)] = col_type
        _persist_and_refresh("clock_letters_column_types", types)
        print(f"clock_letters column '{color}' → {col_type}")

    def mouse_clock_dense_set_row_type(color: str, row_type: str):
        """Set a dense_grid color row to 'letters' or 'line'."""
        from ..core.config import get_setting as _gs, set_setting as _ss
        from ..features.dense_grid.config import get_dense_grid_colors
        colors = get_dense_grid_colors()
        if color not in colors:
            print(f"clock row: color '{color}' not in dense_grid colors")
            return
        types = list(_gs("dense_grid_row_types") or ["letters"] * len(colors))
        while len(types) < len(colors):
            types.append("letters")
        types[colors.index(color)] = row_type
        _persist_and_refresh("dense_grid_row_types", types)
        print(f"dense_grid row '{color}' → {row_type}")
