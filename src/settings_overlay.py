"""Clock settings overlay — DismissibleOverlay-based settings panel.

Owns lifecycle (show/hide/init), adjust/reset logic, and SETTINGS_SPEC.
Drawing lives in settings_overlay_draw.py.

NOTE: overlay_kit lives in trillium_talon which loads AFTER this package
(trillium < trillium_talon alphabetically). We must defer the import to
avoid module-load-order failures on Talon restart.
"""

from .core.config import (
    get_setting, set_setting, _DEFAULTS,
)
from .core.constants import DISPLAY_MODES
from .features.clock_letters.config import set_column_preset
from .features.clock_letters.column_presets import PRESET_NAMES
from . import settings_overlay_draw


def _get_overlay_kit():
    """Lazy import of overlay_kit to avoid load-order issues."""
    from trillium.utils.overlay_kit import DismissibleOverlay
    return DismissibleOverlay


# Formatters
_fi = lambda v: str(int(v))
_ff = lambda v: f"{v:.1f}"
_fm = lambda v: f"{int(v)}ms"
_fs = lambda v: str(v)

# Settings spec: tuples of (key, label, default, increment, format_fn)
# or section headers as plain strings
SETTINGS_SPEC = [
    "General",
    ("display_mode",            "Display Mode", "dense_grid", DISPLAY_MODES, _fs),
    ("default_radius",          "Radius",         300,          50,    _fi),
    ("min_radius",              "Min Radius",      20,           5,    _fi),
    ("debounce_interval_ms",    "Debounce",       150,          25,    _fm),
    ("line_thickness",          "Line Thickness",    2,           1,    _fi),
    ("dot_radius",              "Dot Size",          5,           1,    _fi),
    "Dense Grid",
    ("dense_grid_spacing_x",   "Spacing X",        14,           1,    _fi),
    ("dense_grid_spacing_y",   "Spacing Y",        14,           1,    _fi),
    "Clock Ring",
    ("clock_ring_ring_spacing", "Ring Spacing",   18.0,         2.0,  _ff),
    ("clock_ring_fade_out_ms",  "Fade Out",       4000,         500,  _fm),
    ("clock_ring_fade_in_ms",   "Fade In",        1000,         250,  _fm),
    ("clock_ring_fade_delay_ms","Fade Delay",     2000,         500,  _fm),
    ("clock_ring_fade_bg_max",  "BG Max",          0.7,         0.1,  _ff),
    ("clock_ring_fade_bg_min",  "BG Min",          0.1,         0.1,  _ff),
    ("clock_ring_fade_icon_min","Icon Min",        0.3,         0.1,  _ff),
    "Clock Letters",
    ("clock_letters_column_preset", "Column Layout", "reference", PRESET_NAMES, _fs),
    ("clock_letters_margin_x",      "Margin X",       24,  10,  _fi),
    ("clock_letters_margin_y",      "Margin Y",       32,  10,  _fi),
    ("clock_letters_box_size",      "Box Size",       24,   1,  _fi),
    ("clock_letters_font_size",     "Font Size",      18,   1,  _fi),
]

# Build flat list of adjustable settings (excluding section headers) for indexing
_ADJUSTABLE = [s for s in SETTINGS_SPEC if isinstance(s, tuple)]


def _get_default(key, spec_default):
    """Get default from _DEFAULTS if available, else use spec default."""
    return _DEFAULTS.get(key, spec_default)


def _cycle_list(current, values, direction):
    """Cycle through a list of values."""
    try:
        idx = values.index(current)
    except ValueError:
        idx = 0
    return values[(idx + direction) % len(values)]


_CUSTOM_SETTERS = {
    "clock_letters_column_preset": lambda value: set_column_preset(value),
}


def adjust(index: int, direction: int):
    """Adjust setting at 1-based index. direction: 1=increase, -1=decrease."""
    if index < 1 or index > len(_ADJUSTABLE):
        return
    key, _, default, increment, _ = _ADJUSTABLE[index - 1]
    current = get_setting(key, _get_default(key, default))
    if isinstance(increment, list):
        new_val = _cycle_list(current, increment, direction)
    else:
        new_val = current + increment * direction
        if isinstance(default, float):
            new_val = round(new_val, 2)
        elif isinstance(default, int):
            new_val = int(new_val)
    if key in _CUSTOM_SETTERS:
        _CUSTOM_SETTERS[key](new_val)
    else:
        set_setting(key, new_val, persist=True)
    _get_overlay().freeze()


def reset(index: int):
    """Reset setting at 1-based index to its default."""
    if index < 1 or index > len(_ADJUSTABLE):
        return
    key, _, default, _, _ = _ADJUSTABLE[index - 1]
    set_setting(key, _get_default(key, default), persist=True)
    _get_overlay().freeze()


# ── Draw shim — delegates to settings_overlay_draw ──

def _on_draw(c, overlay):
    settings_overlay_draw.draw_overlay(
        c, overlay, SETTINGS_SPEC, _ADJUSTABLE, _get_default,
    )


_on_hide_callback = None
_overlay = None


def _get_overlay():
    """Lazily create the DismissibleOverlay on first use."""
    global _overlay
    if _overlay is None:
        DismissibleOverlay = _get_overlay_kit()
        _overlay = DismissibleOverlay(
            on_draw=_on_draw, auto_hide="60s",
            on_hide=lambda: _on_hide_callback and _on_hide_callback(),
        )
    return _overlay


def set_on_hide(callback):
    """Register a callback for when the overlay is dismissed."""
    global _on_hide_callback
    _on_hide_callback = callback


def show():
    _get_overlay().show()

def hide():
    _get_overlay().hide()

def is_showing() -> bool:
    return _get_overlay().is_showing
