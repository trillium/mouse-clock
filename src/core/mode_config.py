"""
Per-display-mode configuration.

Each display mode (e.g. "circles", "clock_letters") can override the global
active colors / styles / letters with its own list. Overrides are stored in
the settings registry under keys like "<mode>_active_<dimension>".

One-way dependency: this module imports settings I/O from ``config``; the
reverse import is forbidden to keep the module graph acyclic.
"""

from .config import (
    ALL_COLORS,
    ALL_LETTERS,
    ALL_LINE_STYLES,
    _settings,
    _auto_save,
    get_setting,
    set_setting,
)


CONFIGURABLE_MODES = ["circles", "clock_letters"]

# Map dimension names to their global getter and validation set
_DIMENSION_INFO = {
    "colors": {"global_key": "active_colors", "all_items": ALL_COLORS},
    "styles": {"global_key": "active_styles", "all_items": ALL_LINE_STYLES},
    "horizontal_styles": {"global_key": "active_styles", "all_items": ALL_LINE_STYLES},
    "vertical_styles": {"global_key": "active_styles", "all_items": ALL_LINE_STYLES},
    "letters": {"global_key": "active_letters", "all_items": ALL_LETTERS},
}


def _mode_key(mode: str, dimension: str) -> str:
    """Build the settings key for a per-mode dimension."""
    return f"{mode}_active_{dimension}"


def get_mode_config(mode: str, dimension: str) -> list:
    """Get the active items for a mode+dimension, falling back to global.

    Args:
        mode: One of CONFIGURABLE_MODES
        dimension: "colors", "styles", or "letters"

    Returns:
        List of active items for this mode, or the global list if no override.
    """
    key = _mode_key(mode, dimension)
    per_mode = get_setting(key)
    if per_mode is not None:
        return list(per_mode)
    info = _DIMENSION_INFO.get(dimension)
    if info:
        return list(get_setting(info["global_key"], info["all_items"]))
    return []


def set_mode_config(mode: str, dimension: str, items: list):
    """Set the full list of active items for a mode+dimension.

    Args:
        mode: One of CONFIGURABLE_MODES
        dimension: "colors", "styles", or "letters"
        items: The new list of items
    """
    set_setting(_mode_key(mode, dimension), list(items))
    _auto_save()


def add_mode_item(mode: str, dimension: str, item: str) -> bool:
    """Add an item to a mode's dimension list (copy-on-write from global).

    Validates against the full set of allowed items for this dimension.

    Args:
        mode: One of CONFIGURABLE_MODES
        dimension: "colors", "styles", or "letters"
        item: Item to add

    Returns:
        True if added, False if invalid or already present.
    """
    info = _DIMENSION_INFO.get(dimension)
    if not info or item not in info["all_items"]:
        return False
    current = get_mode_config(mode, dimension)
    if item in current:
        return False
    current.append(item)
    set_mode_config(mode, dimension, current)
    return True


def remove_mode_item(mode: str, dimension: str, item: str) -> bool:
    """Remove an item from a mode's dimension list (copy-on-write from global).

    Args:
        mode: One of CONFIGURABLE_MODES
        dimension: "colors", "styles", or "letters"
        item: Item to remove

    Returns:
        True if removed, False if not present.
    """
    current = get_mode_config(mode, dimension)
    if item not in current:
        return False
    current.remove(item)
    set_mode_config(mode, dimension, current)
    return True


def reset_mode_config(mode: str, dimension: str):
    """Delete the per-mode override, restoring fallback to global.

    Args:
        mode: One of CONFIGURABLE_MODES
        dimension: "colors", "styles", or "letters"
    """
    key = _mode_key(mode, dimension)
    if key in _settings:
        del _settings[key]
        _auto_save()
