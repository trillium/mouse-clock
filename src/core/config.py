"""
Settings management for the mouse clock system.

JSON I/O, get/set/reset, and active accessors. Per-display-mode configuration
lives in ``mode_config.py``. Pure constants live in ``constants.py`` and are
re-exported here.
"""

from .constants import *  # noqa: F401,F403 — re-export all constants

# =============================================================================
# Settings Management
# =============================================================================

import json
from typing import Any, Dict
from pathlib import Path

# Default settings file path (in the mouse-clock directory)
_SETTINGS_FILE = Path(__file__).parent.parent / "settings.json"

# All available line styles
# Disabled: morse, barb, spike, saw (asymmetric), zig, wave
ALL_LINE_STYLES = [
    "solid", "dash", "dot", "tick", "blip", "long",
]

# All available color names (excluding "center" which is a special position)
ALL_COLORS = list(DISPLAY_COLORS)

# All available letters (full alphabet for clock_letters mode)
ALL_LETTERS = list("abcdefghijklmnopqrstuvwxyz")

# Default settings registry
_DEFAULTS: Dict[str, Any] = {
    "default_radius": DEFAULT_RADIUS,
    "min_radius": MIN_RADIUS,
    "debounce_interval_ms": 150,
    "line_thickness": DEFAULT_STROKE_WIDTH,
    "dot_radius": DEFAULT_DOT_RADIUS,
    "active_colors": list(ALL_COLORS),
    "active_styles": list(ALL_LINE_STYLES),
    "active_letters": list(ALL_LETTERS),
    "view_pipeline": None,  # None = use DEFAULT_VIEW_PIPELINE from constants
    "dense_grid_spacing_x": 14,
    "dense_grid_spacing_y": 14,
    "fade_style": "uniform",  # global fallback: "uniform", "wave", or "cascade"
    "clock_letters_fade_style": "wave",  # per-view override for clock_letters mode
    "dense_grid_fade_style": "cascade",  # per-view override for dense_grid mode
    # If True, clock_letters paints a semi-transparent black wash over the
    # entire screen behind the letter grid. If False (default), only the
    # per-letter [ A ]-style background boxes are drawn — same approach as
    # dense_grid, which scopes its backdrop to the grid bounds.
    "clock_letters_full_screen_wash": False,
    # Per-view animation switches. When True (default), the view runs its
    # configured FadeAnimator pulse (breathing alpha for clock_letters and
    # circles; cascade sweep for dense_grid). When False, the view sits at
    # static 255 alpha — no pulse, no wave sweep.
    #
    # dense_grid is special: its draw callback re-reads the mouse position
    # on every fire, and the pulse is what triggers those fires. With
    # animation off, adapter_lifecycle installs a ~30fps redraw cron so
    # mouse tracking still works (see _start_static_redraw).
    "circles_animation": True,
    "clock_letters_animation": False,
    "dense_grid_animation": True,
    # If True, dense_grid paints a semi-transparent black rectangle behind
    # the grid (mouse-centered, scoped to grid bounds + padding). If False
    # (default), only the per-letter cells carry opacity — the area around
    # the grid stays clear. Mirrors clock_letters_full_screen_wash.
    "dense_grid_background_enabled": False,
    "wave_width": 0.3,  # transition band width for wave fade (0.0-1.0)
    "cascade_sweep_ms": 2500,  # ms for one half-sweep of the cascade wave (each direction)
    "cascade_min_alpha": 100,  # minimum overall alpha during cascade pulse (0-255)
    # clock_letters layout
    "clock_letters_margin_x": 24,
    "clock_letters_margin_y": 32,
    "clock_letters_box_size": 24,
    "clock_letters_font_size": 18,
    "clock_letters_font_family": "Menlo",
}

# Runtime settings (can be modified)
_settings: Dict[str, Any] = _DEFAULTS.copy()

# Setting change listeners: {name: [callback, ...]}
_listeners: Dict[str, list] = {}


def on_setting_change(name: str, callback):
    """Register a callback for when a specific setting changes. callback(new_value)."""
    _listeners.setdefault(name, []).append(callback)


def _notify_listeners(name: str, value: Any):
    """Notify listeners for a setting change."""
    for cb in _listeners.get(name, []):
        cb(value)


def get_setting(name: str, default: Any = None) -> Any:
    """Retrieve a setting value, falling back to ``default`` if unknown."""
    if name in _settings:
        return _settings[name]
    if name in _DEFAULTS:
        return _DEFAULTS[name]
    return default


def set_setting(name: str, value: Any, persist: bool = False):
    """Update a setting at runtime. If ``persist``, save to disk after."""
    old = _settings.get(name)
    _settings[name] = value
    if persist:
        _auto_save()
    if value != old:
        _notify_listeners(name, value)


def reset_setting(name: str):
    """Restore a setting to its default value."""
    if name in _DEFAULTS:
        _settings[name] = _DEFAULTS[name]
    elif name in _settings:
        del _settings[name]


def reset_all_settings():
    """Restore all settings to defaults."""
    _settings.clear()
    _settings.update(_DEFAULTS)


def get_all_settings() -> Dict[str, Any]:
    """Get copy of all current settings."""
    return _settings.copy()


def load_settings(file_path: str) -> bool:
    """Load settings from a JSON file. Returns True on success."""
    try:
        path = Path(file_path)
        if path.exists():
            with open(path, 'r') as f:
                loaded = json.load(f)
                _settings.update(loaded)
            return True
    except Exception as e:
        print(f"mouse-clock: failed to load settings from {file_path}: {e}")
    return False


def save_settings(file_path: str) -> bool:
    """Persist current settings to a JSON file. Returns True on success."""
    try:
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(_settings, f, indent=2)
        return True
    except Exception as e:
        print(f"mouse-clock: failed to save settings to {file_path}: {e}")
    return False


def _auto_save():
    """Save settings to the default file (called after mode config changes)."""
    save_settings(str(_SETTINGS_FILE))


def flush_settings():
    """Persist current in-memory settings to disk."""
    _auto_save()


def load_default_settings() -> bool:
    """Load settings from the default file on startup."""
    return load_settings(str(_SETTINGS_FILE))


# Auto-load settings when this module is first imported by Talon
if load_default_settings():
    print("mouse-clock: loaded settings from settings.json")


# =============================================================================
# Active Configuration Accessors
# =============================================================================

def get_active_colors() -> list:
    """Get the list of currently active color names."""
    return get_setting("active_colors", ALL_COLORS)


def get_active_styles() -> list:
    """Get the list of currently active line style names."""
    return get_setting("active_styles", ALL_LINE_STYLES)


def get_active_letters() -> list:
    """Get the list of currently active letters."""
    return get_setting("active_letters", ALL_LETTERS)


# =============================================================================
# Fade Style Accessors (per-view, with global fallback)
# =============================================================================

# Valid fade style values across all views
_VALID_FADE_STYLES = ("uniform", "wave", "cascade", "ticker", "box_contained")


def _resolve_fade_style(per_view_key: str) -> str:
    """Resolve a per-view fade style with fallback to global "fade_style".

    Returns one of "uniform", "wave", "cascade", "ticker", or "box_contained".
    If neither the per-view setting nor the global setting holds a valid value,
    returns "uniform" so renderers degrade gracefully instead of crashing.
    """
    value = get_setting(per_view_key)
    if value in _VALID_FADE_STYLES:
        return value
    fallback = get_setting("fade_style", "uniform")
    if fallback in _VALID_FADE_STYLES:
        return fallback
    return "uniform"


def get_clock_letters_fade_style() -> str:
    """Fade style for clock_letters view: "uniform" | "wave" | "cascade" | "ticker" | "box_contained"."""
    return _resolve_fade_style("clock_letters_fade_style")


def get_dense_grid_fade_style() -> str:
    """Fade style for dense_grid view: "uniform" | "wave" | "cascade" | "ticker" | "box_contained"."""
    return _resolve_fade_style("dense_grid_fade_style")


def get_fade_style_for_mode(mode: str) -> str:
    """Resolve the active fade style for a given display mode.

    Maps the display mode name to its per-view setting; unknown modes
    fall back to the global "fade_style".
    """
    if mode == "clock_letters":
        return get_clock_letters_fade_style()
    if mode == "dense_grid":
        return get_dense_grid_fade_style()
    fallback = get_setting("fade_style", "uniform")
    return fallback if fallback in _VALID_FADE_STYLES else "uniform"
